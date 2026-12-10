import re

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalog.models import MediaItem
from friends.models import FriendRequest
from tracking.models import WatchEntry

User = get_user_model()


def track(user, tmdb_id, title, status):
    item, _ = MediaItem.objects.get_or_create(
        media_type="tv", tmdb_id=tmdb_id, defaults={"title": title, "last_fetched_at": timezone.now()}
    )
    extra = {"completed_at": timezone.now()} if status == "completed" else {}
    return WatchEntry.objects.create(user=user, media_item=item, status=status, **extra)


def section(html, section_id):
    match = re.search(rf'<section[^>]*id="{section_id}".*?</section>', html, re.S)
    return match.group(0) if match else ""


class ProfileShowsOnlyWhatPrivacyAllowsTests(TestCase):
    """PRD stories 11-13: friends see activity (unless "Only me"); non-friends see only the username."""

    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")
        cls.priya = User.objects.create_user(username="PriyaPatel", password="pw-12345-abc",
                                             activity_visibility="only_me")
        cls.leo = User.objects.create_user(username="LeoMartins", password="pw-12345-abc")
        FriendRequest.objects.create(from_user=cls.maya, to_user=cls.sam, status="accepted")
        FriendRequest.objects.create(from_user=cls.priya, to_user=cls.maya, status="accepted")

        track(cls.maya, 1, "Arcane", "completed")
        track(cls.sam, 1, "Arcane", "completed")
        track(cls.sam, 2, "Shōgun", "watching")
        track(cls.priya, 3, "Frieren", "watching")
        track(cls.leo, 4, "Fallout", "watching")

    def setUp(self):
        self.client.force_login(self.maya)

    def profile(self, user):
        return self.client.get(reverse("accounts:profile", args=[user.username])).content.decode()

    def test_each_viewer_type_sees_exactly_what_is_allowed(self):
        # A friend with "Friends": their titles, and the titles you have in common.
        sam = self.profile(self.sam)
        self.assertIn("Shōgun", sam)
        self.assertIn("Arcane", section(sam, "in-common"))

        # A friend with "Only me": a privacy notice, none of their titles.
        priya = self.profile(self.priya)
        self.assertIn("This user's activity is private", priya)
        self.assertNotIn("Frieren", priya)

        # A non-friend: only the username and a Send request button.
        leo = self.profile(self.leo)
        self.assertIn("LeoMartins", leo)
        self.assertIn("Send request", leo)
        self.assertNotIn("Fallout", leo)
        self.assertNotIn("activity is private", leo)


class ProfilePageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")
        FriendRequest.objects.create(from_user=cls.maya, to_user=cls.sam, status="accepted")
        done = track(cls.sam, 1, "Arcane", "completed")
        done.rating = 10
        done.save()
        watching = track(cls.sam, 2, "Shōgun", "watching")
        watching.rating = 7  # kept from earlier; hidden while watching
        watching.save()

    def setUp(self):
        self.client.force_login(self.maya)

    def test_lookup_ignores_capitals_and_keeps_display_capitals(self):
        response = self.client.get("/u/samokafor/")
        self.assertContains(response, "<h1 class=\"page-title\">SamOkafor</h1>", html=False)

    def test_unknown_username_is_404(self):
        self.assertEqual(self.client.get("/u/nobody/").status_code, 404)

    def test_titles_grouped_by_status_with_ratings_only_where_allowed(self):
        card = section(self.client.get("/u/SamOkafor/").content.decode(), "profile-titles")
        self.assertIn("Arcane", card)
        self.assertIn("★ 10", card)
        self.assertIn("Shōgun", card)
        self.assertNotIn("★ 7", card)

    def test_own_profile_shows_privacy_form_and_own_titles_but_no_in_common(self):
        track(self.maya, 3, "Dune", "planned")
        html = self.client.get("/u/MayaChen/").content.decode()
        self.assertIn('id="privacy-setting"', html)
        self.assertIn("Dune", html)
        self.assertNotIn('id="in-common"', html)
        self.assertNotIn("Send request", html)

    def test_others_do_not_see_privacy_form(self):
        self.assertNotIn('id="privacy-setting"', self.client.get("/u/SamOkafor/").content.decode())

    def test_profile_requires_login(self):
        self.client.logout()
        self.assertTrue(self.client.get("/u/SamOkafor/")["Location"].startswith("/accounts/login/"))


class FriendButtonTests(TestCase):
    """PRD story 14: the profile button reflects the relationship and works in place."""

    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")

    def setUp(self):
        self.client.force_login(self.maya)

    def button(self):
        return section_or_div(self.client.get("/u/SamOkafor/").content.decode())

    def test_button_for_each_relationship(self):
        self.assertIn("Send request", self.button())
        request = FriendRequest.objects.create(from_user=self.maya, to_user=self.sam)
        self.assertIn("Request pending", self.button())
        request.delete()
        FriendRequest.objects.create(from_user=self.sam, to_user=self.maya)
        self.assertIn("Accept", self.button())
        FriendRequest.objects.update(status="accepted")
        self.assertIn("Unfriend", self.button())

    def test_send_from_profile_returns_updated_button_and_badge(self):
        html = self.client.post(reverse("friends:send"), {"username": "SamOkafor", "context": "profile"},
                                headers={"HX-Request": "true"}).content.decode()
        self.assertIn('id="friend-action"', html)
        self.assertIn("Request pending", html)
        self.assertIn('id="friends-badge"', html)
        self.assertNotIn('id="friends-content"', html)

    def test_accept_and_unfriend_from_profile(self):
        request = FriendRequest.objects.create(from_user=self.sam, to_user=self.maya)
        accepted = self.client.post(reverse("friends:accept", args=[request.pk]), {"context": "profile"}).content.decode()
        self.assertIn("Unfriend", accepted)
        unfriended = self.client.post(reverse("friends:unfriend", args=["SamOkafor"]), {"context": "profile"}).content.decode()
        self.assertIn("Send request", unfriended)
        self.assertIn("You&#x27;ll stay in any shared lists or groups", unfriended)


def section_or_div(html):
    match = re.search(r'<div id="friend-action".*?</div>', html, re.S)
    return match.group(0) if match else ""


class PrivacyFormTests(TestCase):
    """PRD story 15: only you can change your privacy setting."""

    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")

    def setUp(self):
        self.client.force_login(self.maya)

    def test_owner_can_switch_to_only_me_and_back(self):
        response = self.client.post(reverse("accounts:privacy", args=["mayachen"]), {"activity_visibility": "only_me"})
        self.assertRedirects(response, "/u/MayaChen/")
        self.maya.refresh_from_db()
        self.assertEqual(self.maya.activity_visibility, "only_me")
        self.client.post(reverse("accounts:privacy", args=["MayaChen"]), {"activity_visibility": "friends"})
        self.maya.refresh_from_db()
        self.assertEqual(self.maya.activity_visibility, "friends")

    def test_cannot_change_someone_elses_setting(self):
        response = self.client.post(reverse("accounts:privacy", args=["SamOkafor"]), {"activity_visibility": "only_me"})
        self.assertEqual(response.status_code, 404)
        self.sam.refresh_from_db()
        self.assertEqual(self.sam.activity_visibility, "friends")

    def test_invalid_value_is_rejected_and_get_is_not_allowed(self):
        self.assertEqual(self.client.post(reverse("accounts:privacy", args=["MayaChen"]), {"activity_visibility": "public"}).status_code, 400)
        self.assertEqual(self.client.get(reverse("accounts:privacy", args=["MayaChen"])).status_code, 405)

    def test_switching_to_only_me_hides_activity_from_friends(self):
        FriendRequest.objects.create(from_user=self.maya, to_user=self.sam, status="accepted")
        track(self.maya, 1, "Arcane", "completed")
        self.client.post(reverse("accounts:privacy", args=["MayaChen"]), {"activity_visibility": "only_me"})
        self.client.force_login(self.sam)
        html = self.client.get("/u/MayaChen/").content.decode()
        self.assertIn("This user's activity is private", html)
        self.assertNotIn("Arcane", html)


class AccountMenuTests(TestCase):
    def test_account_menu_links_to_own_profile(self):
        maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        self.client.force_login(maya)
        self.assertContains(self.client.get(reverse("core:home")), 'href="/u/MayaChen/">Profile</a>')

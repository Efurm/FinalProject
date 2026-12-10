import re
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalog.models import MediaItem
from tracking.models import WatchEntry

User = get_user_model()


def section_html(response, section_id):
    """The HTML of one dashboard card, found by its id."""
    html = response.content.decode()
    match = re.search(rf'<section[^>]*id="{section_id}".*?</section>', html, re.S)
    return match.group(0) if match else ""


class RecentlyCompletedOrderTests(TestCase):
    """PRD stories 32-33: "Recently completed" is ordered by when titles were completed,
    so editing an old title (e.g. re-rating it) never moves it to the top."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        now = timezone.now()
        arcane = MediaItem.objects.create(media_type="tv", tmdb_id=94605, title="Arcane", last_fetched_at=now)
        dune = MediaItem.objects.create(media_type="movie", tmdb_id=693134, title="Dune: Part Two", last_fetched_at=now)

        old = WatchEntry.objects.create(user=cls.user, media_item=arcane, status="completed", rating=10)
        recent = WatchEntry.objects.create(user=cls.user, media_item=dune, status="completed", rating=9)
        # Arcane was completed 10 days ago but edited (re-rated) just now;
        # Dune was completed yesterday and not touched since.
        WatchEntry.objects.filter(pk=old.pk).update(completed_at=now - timedelta(days=10), updated_at=now)
        WatchEntry.objects.filter(pk=recent.pk).update(
            completed_at=now - timedelta(days=1), updated_at=now - timedelta(days=1)
        )

    def test_recently_completed_is_ordered_by_completion_time_not_last_edit(self):
        self.client.force_login(self.user)
        card = section_html(self.client.get(reverse("core:home")), "recently-completed")

        self.assertIn("Dune: Part Two", card)
        self.assertIn("Arcane", card)
        self.assertLess(card.index("Dune: Part Two"), card.index("Arcane"))


def track(user, tmdb_id, title, status, **extra):
    item = MediaItem.objects.create(media_type="tv", tmdb_id=tmdb_id, title=title, last_fetched_at=timezone.now())
    return WatchEntry.objects.create(user=user, media_item=item, status=status, **extra)


class DashboardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="sam", password="pw-12345-abc")

    def setUp(self):
        self.client.force_login(self.maya)

    def test_logged_out_visitors_see_landing_page(self):
        self.client.logout()
        response = self.client.get(reverse("core:home"))
        self.assertTemplateUsed(response, "core/home.html")
        self.assertContains(response, "Create an account")

    def test_dashboard_has_the_three_tracking_cards(self):
        response = self.client.get(reverse("core:home"))
        self.assertTemplateUsed(response, "core/dashboard.html")
        for card in ("continue-watching", "my-titles-card", "recently-completed"):
            self.assertIn(f'id="{card}"', response.content.decode())

    def test_continue_watching_is_newest_first_and_capped_at_six(self):
        now = timezone.now()
        for i in range(8):
            entry = track(self.maya, 100 + i, f"Show {i}", "watching")
            WatchEntry.objects.filter(pk=entry.pk).update(updated_at=now - timedelta(hours=i))
        card = section_html(self.client.get(reverse("core:home")), "continue-watching")
        titles = re.findall(r'class="cw-title"[^>]*>([^<]+)<', card)
        self.assertEqual(titles, [f"Show {i}" for i in range(6)])

    def test_recently_completed_capped_at_six_with_rating_badges(self):
        now = timezone.now()
        for i in range(7):
            track(self.maya, 200 + i, f"Done {i}", "completed", rating=i + 1, completed_at=now - timedelta(days=i))
        card = section_html(self.client.get(reverse("core:home")), "recently-completed")
        self.assertIn("Done 0", card)
        self.assertNotIn("Done 6", card)
        self.assertIn("★ 1", card)

    def test_only_own_data_appears(self):
        track(self.sam, 300, "Sams Show", "watching")
        track(self.sam, 301, "Sams Finished", "completed", completed_at=timezone.now())
        html = self.client.get(reverse("core:home")).content.decode()
        self.assertNotIn("Sams Show", html)
        self.assertNotIn("Sams Finished", html)

    def test_empty_states(self):
        html = self.client.get(reverse("core:home")).content.decode()
        self.assertIn("Nothing in progress", html)
        self.assertIn("Nothing completed yet", html)
        self.assertIn("Nothing here yet", html)

    def test_my_titles_card_tabs_do_not_change_address_bar(self):
        html = section_html(self.client.get(reverse("core:home")), "my-titles-card")
        self.assertIn("embed=1", html)
        self.assertNotIn("hx-push-url", html)

    def test_embedded_tab_request_keeps_tabs_embedded(self):
        response = self.client.get(reverse("tracking:my_titles") + "?status=completed&embed=1", headers={"HX-Request": "true"})
        self.assertNotContains(response, "hx-push-url")
        self.assertContains(response, "embed=1")

    def test_status_change_in_embedded_card_keeps_tabs_embedded(self):
        track(self.maya, 400, "Shōgun", "watching")
        response = self.client.post(
            reverse("tracking:set_status", args=["tv", 400]),
            {"status": "completed", "context": "my_titles", "tab": "watching", "embedded": "1"},
            headers={"HX-Request": "true"},
        )
        self.assertContains(response, 'hx-swap-oob="true"')
        self.assertNotContains(response, "hx-push-url")


class DashboardFriendsCardTests(TestCase):
    """PRD story 44: friends with what they're watching and titles in common; private friends hidden."""

    @classmethod
    def setUpTestData(cls):
        from friends.models import FriendRequest

        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")
        cls.priya = User.objects.create_user(username="PriyaPatel", password="pw-12345-abc", activity_visibility="only_me")
        cls.leo = User.objects.create_user(username="LeoMartins", password="pw-12345-abc")
        FriendRequest.objects.create(from_user=cls.maya, to_user=cls.sam, status="accepted")
        FriendRequest.objects.create(from_user=cls.maya, to_user=cls.priya, status="accepted")
        cls.request = FriendRequest.objects.create(from_user=cls.leo, to_user=cls.maya)
        arcane = track(cls.maya, 1, "Arcane", "completed", completed_at=timezone.now())
        WatchEntry.objects.create(user=cls.sam, media_item=arcane.media_item, status="completed", completed_at=timezone.now())
        track(cls.sam, 2, "Shōgun", "watching")
        track(cls.priya, 3, "Frieren", "watching")

    def setUp(self):
        self.client.force_login(self.maya)

    def card(self):
        return section_html(self.client.get(reverse("core:home")), "friends-card")

    def test_visible_friend_shows_watching_posters_and_in_common_count(self):
        card = self.card()
        self.assertIn("SamOkafor", card)
        self.assertIn('title="Shōgun"', card)
        self.assertIn("1 in common", card)
        self.assertIn('href="/u/SamOkafor/"', card)

    def test_private_friend_shows_activity_is_private_and_nothing_else(self):
        card = self.card()
        self.assertIn("PriyaPatel", card)
        self.assertIn("Activity is private", card)
        self.assertNotIn("Frieren", card)

    def test_pending_requests_at_top_with_working_buttons(self):
        card = self.card()
        self.assertLess(card.index("LeoMartins"), card.index("SamOkafor"))
        response = self.client.post(reverse("friends:accept", args=[self.request.pk]), {"context": "dashboard"},
                                    headers={"HX-Request": "true"})
        html = response.content.decode()
        self.assertIn('id="friends-card"', html)
        self.assertIn("You and LeoMartins are now friends", html)
        self.assertIn('id="friends-badge"', html)

    def test_no_friends_shows_empty_state(self):
        loner = User.objects.create_user(username="Loner", password="pw-12345-abc")
        self.client.force_login(loner)
        self.assertIn("No friends yet", self.card())

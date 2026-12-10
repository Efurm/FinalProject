from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from friends.models import FriendRequest

User = get_user_model()


class CrossedRequestBecomesFriendshipTests(TestCase):
    """PRD stories 36 and 41: sending to someone who already asked you makes you friends;
    the username is matched ignoring capitals."""

    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")

    def test_sending_to_someone_who_already_asked_you_accepts_their_request(self):
        FriendRequest.objects.create(from_user=self.sam, to_user=self.maya)  # Sam asked Maya first
        self.client.force_login(self.maya)

        response = self.client.post(reverse("friends:send"), {"username": "SAMOKAFOR"})

        self.assertEqual(FriendRequest.objects.count(), 1)
        friendship = FriendRequest.objects.get()
        self.assertEqual((friendship.from_user, friendship.to_user), (self.sam, self.maya))
        self.assertEqual(friendship.status, FriendRequest.Status.ACCEPTED)
        self.assertContains(response, "You and SamOkafor are now friends")


class OnlyRecipientAcceptsOrDeclinesTests(TestCase):
    """PRD stories 40 and 46: only the person asked can accept or decline;
    declining deletes the request so a new one can be sent later."""

    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")
        cls.priya = User.objects.create_user(username="PriyaPatel", password="pw-12345-abc")

    def test_only_recipient_can_act_and_decline_allows_a_new_request(self):
        request = FriendRequest.objects.create(from_user=self.sam, to_user=self.maya)

        # The sender and an outsider can't accept or decline it.
        for outsider in (self.sam, self.priya):
            self.client.force_login(outsider)
            for action in ("friends:accept", "friends:decline"):
                with self.subTest(user=outsider.username, action=action):
                    response = self.client.post(reverse(action, args=[request.pk]))
                    self.assertEqual(response.status_code, 404)
        request.refresh_from_db()
        self.assertEqual(request.status, FriendRequest.Status.PENDING)

        # The recipient declines: the request is deleted.
        self.client.force_login(self.maya)
        self.client.post(reverse("friends:decline", args=[request.pk]))
        self.assertFalse(FriendRequest.objects.exists())

        # So Sam can send a new request later.
        self.client.force_login(self.sam)
        self.client.post(reverse("friends:send"), {"username": "mayachen"})
        self.assertEqual(FriendRequest.objects.get().status, FriendRequest.Status.PENDING)


class SendMessagesTests(TestCase):
    """Each send case from the plan's table returns its message and creates the right rows."""

    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")

    def setUp(self):
        self.client.force_login(self.maya)

    def send(self, username):
        return self.client.post(reverse("friends:send"), {"username": username})

    def test_not_found(self):
        self.assertContains(self.send("nobody"), "No user with that username")
        self.assertFalse(FriendRequest.objects.exists())

    def test_partial_username_does_not_match(self):
        self.assertContains(self.send("Sam"), "No user with that username")

    def test_yourself(self):
        self.assertContains(self.send("mayachen"), "You can&#x27;t friend yourself")
        self.assertFalse(FriendRequest.objects.exists())

    def test_new_request_is_created_pending(self):
        self.assertContains(self.send("samokafor"), "Friend request sent to SamOkafor")
        request = FriendRequest.objects.get()
        self.assertEqual((request.from_user, request.to_user, request.status), (self.maya, self.sam, "pending"))

    def test_own_pending_request_is_not_duplicated(self):
        self.send("SamOkafor")
        self.assertContains(self.send("SamOkafor"), "Request already pending")
        self.assertEqual(FriendRequest.objects.count(), 1)

    def test_already_friends(self):
        FriendRequest.objects.create(from_user=self.sam, to_user=self.maya, status="accepted")
        self.assertContains(self.send("SamOkafor"), "You&#x27;re already friends")
        self.assertEqual(FriendRequest.objects.count(), 1)


class AcceptTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")

    def test_recipient_accepts_and_both_see_each_other_as_friends(self):
        request = FriendRequest.objects.create(from_user=self.sam, to_user=self.maya)
        self.client.force_login(self.maya)
        response = self.client.post(reverse("friends:accept", args=[request.pk]))
        self.assertContains(response, "You and SamOkafor are now friends")
        request.refresh_from_db()
        self.assertEqual(request.status, "accepted")
        self.client.force_login(self.sam)
        self.assertContains(self.client.get(reverse("friends:index")), "<b>MayaChen</b>")

    def test_accepted_request_cannot_be_accepted_or_declined_again(self):
        request = FriendRequest.objects.create(from_user=self.sam, to_user=self.maya, status="accepted")
        self.client.force_login(self.maya)
        self.assertEqual(self.client.post(reverse("friends:decline", args=[request.pk])).status_code, 404)
        self.assertTrue(FriendRequest.objects.filter(pk=request.pk).exists())


class UnfriendTests(TestCase):
    """PRD story 45-46: unfriend from either side; only the friendship goes; can re-request."""

    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")
        cls.priya = User.objects.create_user(username="PriyaPatel", password="pw-12345-abc")

    def test_unfriend_works_from_either_side_and_shows_note(self):
        for actor, other in ((self.maya, self.sam), (self.sam, self.maya)):
            with self.subTest(actor=actor.username):
                FriendRequest.objects.create(from_user=self.maya, to_user=self.sam, status="accepted")
                self.client.force_login(actor)
                response = self.client.post(reverse("friends:unfriend", args=[other.username]))
                self.assertContains(response, "You&#x27;ll stay in any shared lists or groups")
                self.assertFalse(FriendRequest.objects.exists())

    def test_unfriend_removes_only_that_friendship(self):
        FriendRequest.objects.create(from_user=self.maya, to_user=self.sam, status="accepted")
        FriendRequest.objects.create(from_user=self.priya, to_user=self.maya, status="accepted")
        self.client.force_login(self.maya)
        self.client.post(reverse("friends:unfriend", args=["samokafor"]))
        self.assertEqual(list(FriendRequest.objects.values_list("from_user__username", flat=True)), ["PriyaPatel"])

    def test_cannot_unfriend_a_non_friend_or_cancel_pending_this_way(self):
        FriendRequest.objects.create(from_user=self.maya, to_user=self.sam)  # pending
        self.client.force_login(self.maya)
        self.assertEqual(self.client.post(reverse("friends:unfriend", args=["SamOkafor"])).status_code, 404)
        self.assertEqual(self.client.post(reverse("friends:unfriend", args=["nobody"])).status_code, 404)
        self.assertEqual(FriendRequest.objects.count(), 1)

    def test_new_request_possible_after_unfriending(self):
        FriendRequest.objects.create(from_user=self.maya, to_user=self.sam, status="accepted")
        self.client.force_login(self.maya)
        self.client.post(reverse("friends:unfriend", args=["SamOkafor"]))
        self.client.post(reverse("friends:send"), {"username": "SamOkafor"})
        self.assertEqual(FriendRequest.objects.get().status, "pending")

    def test_unfriend_button_asks_for_confirmation_with_note(self):
        FriendRequest.objects.create(from_user=self.maya, to_user=self.sam, status="accepted")
        self.client.force_login(self.maya)
        self.assertContains(self.client.get(reverse("friends:index")), 'hx-confirm="Unfriend SamOkafor?')


class FriendsPageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")
        cls.priya = User.objects.create_user(username="PriyaPatel", password="pw-12345-abc")
        cls.leo = User.objects.create_user(username="LeoMartins", password="pw-12345-abc")
        FriendRequest.objects.create(from_user=cls.sam, to_user=cls.maya)                       # incoming
        FriendRequest.objects.create(from_user=cls.maya, to_user=cls.priya)                     # outgoing
        FriendRequest.objects.create(from_user=cls.leo, to_user=cls.maya, status="accepted")    # friend

    def setUp(self):
        self.client.force_login(self.maya)

    def section(self, html, section_id):
        import re
        return re.search(rf'<section[^>]*id="{section_id}".*?</section>', html, re.S).group(0)

    def test_page_shows_each_section(self):
        html = self.client.get(reverse("friends:index")).content.decode()
        self.assertIn("SamOkafor", self.section(html, "incoming-requests"))
        self.assertIn("PriyaPatel", self.section(html, "outgoing-requests"))
        self.assertIn("LeoMartins", self.section(html, "friends-list"))
        self.assertNotIn("SamOkafor", self.section(html, "friends-list"))

    def test_actions_return_page_content_and_badge_out_of_band(self):
        request = FriendRequest.objects.get(from_user=self.sam)
        html = self.client.post(reverse("friends:accept", args=[request.pk]), headers={"HX-Request": "true"}).content.decode()
        self.assertNotIn("<html", html)
        self.assertIn('id="friends-list"', html)
        self.assertRegex(html, r'id="friends-badge" class="badge-slot" hx-swap-oob="true"></span>')  # now zero

    def test_no_user_browsing_anywhere(self):
        html = self.client.get(reverse("friends:index")).content.decode()
        # Strangers (not friends, no requests) are never listed.
        User.objects.create_user(username="StrangerDanger", password="pw-12345-abc")
        self.assertNotIn("StrangerDanger", self.client.get(reverse("friends:index")).content.decode())
        self.assertIn('name="username"', html)

    def test_sidebar_friends_link_is_enabled_and_active(self):
        self.assertContains(self.client.get(reverse("friends:index")), '<a href="/friends/" class="on">')


class BadgeAndAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")
        FriendRequest.objects.create(from_user=cls.sam, to_user=cls.maya)

    def test_badge_shows_incoming_count_on_every_page(self):
        self.client.force_login(self.maya)
        for url in (reverse("core:home"), reverse("tracking:my_titles"), reverse("friends:index")):
            with self.subTest(page=url):
                self.assertContains(self.client.get(url), '<span class="badge" title="1 pending">1</span>')

    def test_sender_sees_no_badge(self):
        self.client.force_login(self.sam)
        self.assertNotContains(self.client.get(reverse("core:home")), 'title="1 pending"')

    def test_writes_are_post_only_and_require_login(self):
        self.client.force_login(self.maya)
        request = FriendRequest.objects.get()
        for url in (reverse("friends:send"), reverse("friends:accept", args=[request.pk]),
                    reverse("friends:decline", args=[request.pk]), reverse("friends:unfriend", args=["SamOkafor"])):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 405)
        self.client.logout()
        for url in (reverse("friends:index"), reverse("friends:send")):
            with self.subTest(url=url, logged_out=True):
                self.assertTrue(self.client.post(url)["Location"].startswith("/accounts/login/"))

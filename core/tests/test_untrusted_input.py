from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalog.models import MediaItem
from friends.models import FriendRequest
from groups.models import GroupInvite, GroupMembership, WatchGroup
from lists.models import ListItem, ListMembership, WatchList
from tracking.models import WatchEntry

User = get_user_model()

# Longer than any integer SQLite can store.
HUGE_ID = "9" * 25


class UntrustedInputTests(TestCase):
    """CLAUDE.md "Treat browser input as untrusted": odd values sent straight to an endpoint
    get a friendly 400 or 404, never a server error (500)."""

    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")
        FriendRequest.objects.create(from_user=cls.maya, to_user=cls.sam, status="accepted")
        cls.watchlist = WatchList.objects.create(owner=cls.maya, name="Horror month")
        ListMembership.objects.create(watchlist=cls.watchlist, user=cls.maya, role="owner")
        cls.club = WatchGroup.objects.create(name="Friday Movie Club", created_by=cls.maya)
        GroupMembership.objects.create(group=cls.club, user=cls.maya, role="admin")

    def setUp(self):
        self.client.force_login(self.maya)
        # Report a crash as a 500 response, so a failing test names the status instead of erroring.
        self.client.raise_request_exception = False

    def test_non_numeric_member_ids_are_400(self):
        for label, url in (
            ("group invite", reverse("groups:invite", args=[self.club.pk])),
            ("list add member", reverse("lists:add_member", args=[self.watchlist.pk])),
        ):
            for value in ("abc", "", "1.5"):
                with self.subTest(label, value=value):
                    response = self.client.post(url, {"user": value, "role": "viewer"})
                    self.assertEqual(response.status_code, 400)
        self.assertFalse(GroupInvite.objects.exists())
        self.assertEqual(ListMembership.objects.filter(watchlist=self.watchlist).count(), 1)

    @patch("catalog.services.tmdb.get_movie")
    def test_impossibly_large_title_ids_are_404(self, get_movie):
        for label, method, url in (
            ("detail page", "get", f"/title/movie/{HUGE_ID}/"),
            ("+ List menu", "get", f"/lists/menu/movie/{HUGE_ID}/"),
            ("set status", "post", f"/titles/movie/{HUGE_ID}/status/"),
            ("rating", "post", f"/titles/movie/{HUGE_ID}/rating/"),
            ("untrack", "post", f"/titles/movie/{HUGE_ID}/untrack/"),
        ):
            with self.subTest(label):
                response = getattr(self.client, method)(url, {"status": "watching", "rating": "5"})
                self.assertEqual(response.status_code, 404)
        get_movie.assert_not_called()

    @patch("catalog.services.tmdb.get_movie")
    def test_bad_title_ids_sent_to_add_to_list_are_400(self, get_movie):
        url = reverse("lists:add_item", args=[self.watchlist.pk])
        for value in (HUGE_ID, "²", "-1", "1e3", ""):
            with self.subTest(value=value):
                response = self.client.post(url, {"media_type": "movie", "tmdb_id": value})
                self.assertEqual(response.status_code, 400)
        get_movie.assert_not_called()
        self.assertFalse(ListItem.objects.exists())


class FormValidationTests(TestCase):
    """Forms reject blank and over-long values with a message, and create nothing."""

    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")

    def setUp(self):
        self.client.force_login(self.maya)

    def test_blank_or_too_long_list_names_are_refused(self):
        for name in ("", "   ", "x" * 101):
            with self.subTest(name=name[:10]):
                response = self.client.post(reverse("lists:create"), {"name": name})
                self.assertEqual(response.status_code, 200)  # the form again, with its error
                self.assertTrue(response.context["form"].errors)
        self.assertFalse(WatchList.objects.exists())

    def test_blank_group_names_and_long_descriptions_are_refused(self):
        for name, description in (("", ""), ("   ", ""), ("x" * 101, ""), ("Club", "d" * 201)):
            with self.subTest(name=name[:10], description=len(description)):
                response = self.client.post(reverse("groups:create"), {"name": name, "description": description})
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context["form"].errors)
        self.assertFalse(WatchGroup.objects.exists())

    def test_blank_friend_username_finds_nobody(self):
        response = self.client.post(reverse("friends:send"), {"username": "   "})
        self.assertContains(response, "No user with that username")
        self.assertFalse(FriendRequest.objects.exists())

    def test_notes_are_cut_to_200_characters(self):
        watchlist = WatchList.objects.create(owner=self.maya, name="Horror month")
        ListMembership.objects.create(watchlist=watchlist, user=self.maya, role="owner")
        media = MediaItem.objects.create(media_type="movie", tmdb_id=1, title="Dune", last_fetched_at=timezone.now())
        item = ListItem.objects.create(watchlist=watchlist, media_item=media, added_by=self.maya)
        self.client.post(reverse("lists:edit_note", args=[watchlist.pk, item.pk]), {"note": "n" * 500})
        item.refresh_from_db()
        self.assertEqual(len(item.note), 200)

    def test_empty_rating_clears_it(self):
        media = MediaItem.objects.create(media_type="movie", tmdb_id=1, title="Dune", last_fetched_at=timezone.now())
        entry = WatchEntry.objects.create(user=self.maya, media_item=media, status="completed", rating=7)
        response = self.client.post(reverse("tracking:set_rating", args=["movie", 1]), {"rating": ""})
        self.assertEqual(response.status_code, 200)
        entry.refresh_from_db()
        self.assertIsNone(entry.rating)

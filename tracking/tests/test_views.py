from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from tracking.models import WatchEntry

User = get_user_model()

SHOGUN_DETAILS = {
    "media_type": "tv", "tmdb_id": 126308, "title": "Shōgun", "year": "2024",
    "release_date": "2024-02-27", "poster_path": "/7O4iVfOMQmdCSxhOg1WnzG1AgYT.jpg",
    "is_anime": False, "overview": "", "genres": [], "runtime": None, "number_of_seasons": 2,
}


class SetStatusCreatesThenUpdatesTests(TestCase):
    """PRD stories 26 and 35: one click sets a status; later clicks change the same entry."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="MayaChen", password="Watch-party-2026!")

    def setUp(self):
        self.client.force_login(self.user)

    @patch("catalog.services.tmdb.get_tv", return_value=SHOGUN_DETAILS)
    def test_first_click_creates_entry_and_later_click_updates_the_same_entry(self, _get_tv):
        url = reverse("tracking:set_status", args=["tv", 126308])

        first = self.client.post(url, {"status": "watching"})
        self.assertEqual(WatchEntry.objects.filter(user=self.user).count(), 1)
        self.assertEqual(WatchEntry.objects.get(user=self.user).status, "watching")
        self.assertContains(first, 'class="pill watching"')

        second = self.client.post(url, {"status": "completed"})
        self.assertEqual(WatchEntry.objects.filter(user=self.user).count(), 1)
        self.assertEqual(WatchEntry.objects.get(user=self.user).status, "completed")
        self.assertContains(second, 'class="pill completed"')


class MyTitlesStatusChangeTests(TestCase):
    """PRD story 34: on My Titles, moving a title to another status removes its row
    from the current tab and updates the tab counts in the same response."""

    @classmethod
    def setUpTestData(cls):
        from django.utils import timezone

        from catalog.models import MediaItem

        cls.user = User.objects.create_user(username="MayaChen", password="Watch-party-2026!")
        now = timezone.now()
        shogun = MediaItem.objects.create(media_type="tv", tmdb_id=126308, title="Shōgun", last_fetched_at=now)
        bear = MediaItem.objects.create(media_type="tv", tmdb_id=136315, title="The Bear", last_fetched_at=now)
        dune = MediaItem.objects.create(media_type="movie", tmdb_id=693134, title="Dune: Part Two", last_fetched_at=now)
        WatchEntry.objects.create(user=cls.user, media_item=shogun, status="watching")
        WatchEntry.objects.create(user=cls.user, media_item=bear, status="watching")
        WatchEntry.objects.create(user=cls.user, media_item=dune, status="completed")

    def setUp(self):
        self.client.force_login(self.user)

    def test_moving_title_to_another_tab_removes_row_and_updates_counts(self):
        response = self.client.post(
            reverse("tracking:set_status", args=["tv", 126308]),
            {"status": "completed", "context": "my_titles", "tab": "watching"},
            headers={"HX-Request": "true"},
        )
        html = response.content.decode()

        # The row is replaced by nothing (no pill, no title): it disappears from the Watching tab.
        self.assertNotIn('class="pill', html)
        self.assertNotIn("Shōgun", html)
        # The tab counts update out-of-band: Watching 2 -> 1, Completed 1 -> 2.
        self.assertRegex(html, r'id="status-tabs"[^>]*hx-swap-oob="true"')
        self.assertRegex(html, r'data-status="watching"[^>]*>Watching <span class="count">1</span>')
        self.assertRegex(html, r'data-status="completed"[^>]*>Completed <span class="count">2</span>')


def make_item(media_type, tmdb_id, title):
    from django.utils import timezone

    from catalog.models import MediaItem

    return MediaItem.objects.create(media_type=media_type, tmdb_id=tmdb_id, title=title, last_fetched_at=timezone.now())


class SetStatusRulesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="MayaChen", password="Watch-party-2026!")

    def setUp(self):
        self.client.force_login(self.user)

    def test_invalid_status_returns_400_and_creates_nothing(self):
        response = self.client.post(reverse("tracking:set_status", args=["tv", 126308]), {"status": "binged"})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(WatchEntry.objects.exists())

    def test_unknown_media_type_returns_404(self):
        response = self.client.post("/titles/person/123/status/", {"status": "watching"})
        self.assertEqual(response.status_code, 404)

    def test_get_is_not_allowed(self):
        response = self.client.get(reverse("tracking:set_status", args=["tv", 126308]))
        self.assertEqual(response.status_code, 405)

    @patch("catalog.services.tmdb.get_tv")
    def test_tmdb_down_for_new_title_shows_error_and_creates_nothing(self, mock_get_tv):
        from catalog import tmdb
        from catalog.models import MediaItem

        mock_get_tv.side_effect = tmdb.TMDBUnavailable("TMDB returned 503")
        response = self.client.post(reverse("tracking:set_status", args=["tv", 126308]), {"status": "watching"})
        self.assertContains(response, "Couldn't add this title right now.")
        self.assertFalse(WatchEntry.objects.exists())
        self.assertFalse(MediaItem.objects.exists())

    @patch("catalog.services.tmdb.get_tv")
    def test_stored_title_needs_no_tmdb(self, mock_get_tv):
        make_item("tv", 126308, "Shōgun")
        self.client.post(reverse("tracking:set_status", args=["tv", 126308]), {"status": "planned"})
        mock_get_tv.assert_not_called()
        self.assertEqual(WatchEntry.objects.get().status, "planned")

    def test_title_data_never_comes_from_the_browser(self):
        make_item("tv", 126308, "Shōgun")
        self.client.post(
            reverse("tracking:set_status", args=["tv", 126308]),
            {"status": "watching", "title": "Hacked title", "poster_path": "/evil.jpg"},
        )
        item = WatchEntry.objects.get().media_item
        self.assertEqual((item.title, item.poster_path), ("Shōgun", ""))

    def test_same_tab_on_my_titles_returns_updated_row(self):
        shogun = make_item("tv", 126308, "Shōgun")
        WatchEntry.objects.create(user=self.user, media_item=shogun, status="watching")
        response = self.client.post(
            reverse("tracking:set_status", args=["tv", 126308]),
            {"status": "watching", "context": "my_titles", "tab": "watching"},
            headers={"HX-Request": "true"},
        )
        self.assertContains(response, "<tr")
        self.assertContains(response, "Shōgun")
        self.assertNotContains(response, "hx-swap-oob")


class StatusEndpointsRequireLoginTests(TestCase):
    def test_logged_out_requests_redirect_to_login(self):
        for name in ("tracking:set_status", "tracking:untrack"):
            with self.subTest(endpoint=name):
                response = self.client.post(reverse(name, args=["tv", 126308]), {"status": "watching"})
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response["Location"].startswith("/accounts/login/"))
        response = self.client.get(reverse("tracking:my_titles"))
        self.assertTrue(response["Location"].startswith("/accounts/login/"))


class UntrackTests(TestCase):
    """PRD story 28: stop tracking deletes only the user's own entry."""

    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="Watch-party-2026!")
        cls.sam = User.objects.create_user(username="sam", password="Watch-party-2026!")
        cls.item = make_item("tv", 126308, "Shōgun")
        WatchEntry.objects.create(user=cls.maya, media_item=cls.item, status="watching")
        WatchEntry.objects.create(user=cls.sam, media_item=cls.item, status="watching")

    def setUp(self):
        self.client.force_login(self.maya)

    def test_untrack_deletes_only_own_entry_and_returns_track_pill(self):
        response = self.client.post(reverse("tracking:untrack", args=["tv", 126308]))
        self.assertFalse(WatchEntry.objects.filter(user=self.maya).exists())
        self.assertTrue(WatchEntry.objects.filter(user=self.sam).exists())
        self.assertContains(response, 'class="pill none"')
        self.assertContains(response, "Track")

    def test_untrack_on_my_titles_removes_row_and_updates_counts(self):
        response = self.client.post(
            reverse("tracking:untrack", args=["tv", 126308]),
            {"context": "my_titles", "tab": "watching"},
            headers={"HX-Request": "true"},
        )
        html = response.content.decode()
        self.assertNotIn("Shōgun", html)
        self.assertRegex(html, r'data-status="watching"[^>]*>Watching <span class="count">0</span>')

    def test_untrack_is_post_only(self):
        self.assertEqual(self.client.get(reverse("tracking:untrack", args=["tv", 126308])).status_code, 405)

    def test_pill_menu_offers_stop_tracking_only_for_tracked_titles(self):
        self.client.post(reverse("tracking:untrack", args=["tv", 126308]))  # Maya: now untracked
        untracked = self.client.post(reverse("tracking:untrack", args=["tv", 126308]))
        self.assertNotContains(untracked, "Stop tracking")
        self.client.force_login(self.sam)
        tracked = self.client.post(reverse("tracking:set_status", args=["tv", 126308]), {"status": "planned"})
        self.assertContains(tracked, "Stop tracking")


class MyTitlesPageTests(TestCase):
    """PRD story 34: see all tracked titles, filtered by status."""

    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="Watch-party-2026!")
        sam = User.objects.create_user(username="sam", password="Watch-party-2026!")
        shogun = make_item("tv", 126308, "Shōgun")
        dune = make_item("movie", 693134, "Dune: Part Two")
        bear = make_item("tv", 136315, "The Bear")
        WatchEntry.objects.create(user=cls.maya, media_item=shogun, status="watching")
        WatchEntry.objects.create(user=cls.maya, media_item=dune, status="completed")
        WatchEntry.objects.create(user=sam, media_item=bear, status="watching")  # someone else's

    def setUp(self):
        self.client.force_login(self.maya)

    def test_defaults_to_watching_and_shows_only_own_entries(self):
        response = self.client.get(reverse("tracking:my_titles"))
        self.assertContains(response, "Shōgun")
        self.assertNotContains(response, "Dune: Part Two")
        self.assertNotContains(response, "The Bear")

    def test_status_tab_filters_entries(self):
        response = self.client.get(reverse("tracking:my_titles") + "?status=completed")
        self.assertContains(response, "Dune: Part Two")
        self.assertNotContains(response, "Shōgun")

    def test_unknown_status_falls_back_to_watching(self):
        response = self.client.get(reverse("tracking:my_titles") + "?status=bogus")
        self.assertContains(response, "Shōgun")

    def test_counts_are_correct_and_only_own(self):
        html = self.client.get(reverse("tracking:my_titles")).content.decode()
        self.assertRegex(html, r'data-status="watching"[^>]*>Watching <span class="count">1</span>')
        self.assertRegex(html, r'data-status="completed"[^>]*>Completed <span class="count">1</span>')
        self.assertRegex(html, r'data-status="planned"[^>]*>Planned <span class="count">0</span>')

    def test_htmx_tab_request_returns_only_tab_content(self):
        response = self.client.get(reverse("tracking:my_titles") + "?status=completed", headers={"HX-Request": "true"})
        html = response.content.decode()
        self.assertNotIn("<html", html)
        self.assertIn('id="status-tabs"', html)
        self.assertIn("Dune: Part Two", html)
        self.assertIn("HX-Request", response["Vary"])

    def test_tabs_push_url_because_url_renders_full_page(self):
        response = self.client.get(reverse("tracking:my_titles"))
        self.assertContains(response, 'hx-push-url="true"')

    def test_empty_tab_shows_empty_state(self):
        response = self.client.get(reverse("tracking:my_titles") + "?status=dropped")
        self.assertContains(response, "Nothing here yet")

    def test_sidebar_my_titles_link_is_enabled_and_active(self):
        response = self.client.get(reverse("tracking:my_titles"))
        self.assertContains(response, '<a href="/titles/" class="on">')

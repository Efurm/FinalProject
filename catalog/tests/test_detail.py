from datetime import date, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalog import tmdb
from catalog.models import MediaItem

User = get_user_model()


class DetailPageOutageFallbackTests(TestCase):
    """PRD stories 24-25: a title's page is never blank or broken when TMDB is down."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        MediaItem.objects.create(
            media_type="tv", tmdb_id=126308, title="Shōgun", poster_path="/shogun.jpg",
            release_date=date(2024, 2, 27), last_fetched_at=timezone.now(),
        )

    def setUp(self):
        self.client.force_login(self.user)
        self.client.raise_request_exception = False  # report crashes as 500s instead of raising

    @patch("catalog.views.tmdb.get_tv", side_effect=tmdb.TMDBUnavailable("TMDB returned 503"))
    def test_tmdb_down_shows_stored_basics_or_friendly_page_never_an_error(self, _get_tv):
        # A stored title: its stored basics plus a notice.
        stored = self.client.get(reverse("catalog:detail", args=["tv", 126308]))
        self.assertEqual(stored.status_code, 200)
        self.assertContains(stored, "Shōgun")
        self.assertContains(stored, "2024")
        self.assertContains(stored, "/shogun.jpg")
        self.assertContains(stored, "Full details are unavailable right now")

        # A title that isn't stored: a friendly page.
        unknown = self.client.get(reverse("catalog:detail", args=["tv", 999999]))
        self.assertEqual(unknown.status_code, 200)
        self.assertContains(unknown, "This title can't be loaded right now")


FRESH_SHOGUN = {
    "media_type": "tv", "tmdb_id": 126308, "title": "Shōgun", "year": "2024",
    "release_date": "2024-02-27", "poster_path": "/new-poster.jpg", "is_anime": False,
    "overview": "", "genres": [], "runtime": None, "number_of_seasons": 2,
}


class StoredTitleRefreshTests(TestCase):
    """Stored copies are refreshed from TMDB after 30 days, and only then (TMDB's 6-month rule)."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="MayaChen", password="pw-12345-abc")

    def setUp(self):
        self.client.force_login(self.user)

    @patch("catalog.views.tmdb.get_configuration")  # keep the test offline
    @patch("catalog.views.tmdb.get_tv", return_value=FRESH_SHOGUN)
    def test_copy_older_than_30_days_is_refreshed_and_recent_copy_is_left_alone(self, _get_tv, _config):
        now = timezone.now()
        stale = MediaItem.objects.create(
            media_type="tv", tmdb_id=126308, title="Shogun (old name)", poster_path="/old-poster.jpg",
            release_date=None, last_fetched_at=now - timedelta(days=31),
        )
        recent_fetch_time = now - timedelta(days=5)
        recent = MediaItem.objects.create(
            media_type="tv", tmdb_id=136315, title="The Bear (old name)", poster_path="/old-bear.jpg",
            last_fetched_at=recent_fetch_time,
        )

        self.client.get(reverse("catalog:detail", args=["tv", 126308]))
        stale.refresh_from_db()
        self.assertEqual(
            (stale.title, stale.poster_path, stale.release_date),
            ("Shōgun", "/new-poster.jpg", date(2024, 2, 27)),
        )
        self.assertGreater(stale.last_fetched_at, now - timedelta(minutes=1))

        _get_tv.return_value = {**FRESH_SHOGUN, "tmdb_id": 136315, "title": "The Bear"}
        self.client.get(reverse("catalog:detail", args=["tv", 136315]))
        recent.refresh_from_db()
        self.assertEqual((recent.title, recent.poster_path), ("The Bear (old name)", "/old-bear.jpg"))
        self.assertEqual(recent.last_fetched_at, recent_fetch_time)


@patch("catalog.views.tmdb.get_configuration")
class DetailPageContentTests(TestCase):
    """PRD story 22: a title's page shows its details and lets you track it."""

    @classmethod
    def setUpTestData(cls):
        from tracking.models import WatchEntry

        cls.user = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        dune = MediaItem.objects.create(media_type="movie", tmdb_id=693134, title="Dune: Part Two",
                                        last_fetched_at=timezone.now())
        WatchEntry.objects.create(user=cls.user, media_item=dune, status="completed", rating=9,
                                  completed_at=timezone.now())

    def setUp(self):
        self.client.force_login(self.user)

    DUNE = {"media_type": "movie", "tmdb_id": 693134, "title": "Dune: Part Two", "year": "2024",
            "release_date": "2024-02-27", "poster_path": "/dune.jpg", "is_anime": False,
            "overview": "Paul Atreides unites with Chani and the Fremen.",
            "genres": ["Science Fiction", "Adventure"], "runtime": 167, "number_of_seasons": None}

    @patch("catalog.views.tmdb.get_movie")
    def test_shows_details_status_and_rating(self, mock_get_movie, _config):
        mock_get_movie.return_value = self.DUNE
        response = self.client.get(reverse("catalog:detail", args=["movie", 693134]))
        for text in ("Dune: Part Two", "2024", "Paul Atreides unites", "Science Fiction", "Adventure",
                     "167 min", 'class="pill completed"', "★ 9", "https://image.tmdb.org/t/p/w342/dune.jpg"):
            self.assertContains(response, text)

    @patch("catalog.views.tmdb.get_tv")
    def test_untracked_tv_title_shows_seasons_and_track_pill(self, mock_get_tv, _config):
        mock_get_tv.return_value = {**self.DUNE, "media_type": "tv", "tmdb_id": 1, "title": "Frieren",
                                    "runtime": None, "number_of_seasons": 2, "is_anime": True}
        response = self.client.get(reverse("catalog:detail", args=["tv", 1]))
        self.assertContains(response, "2 seasons")
        self.assertContains(response, 'class="pill none"')
        self.assertContains(response, '<span class="type anime">Anime</span>')
        self.assertNotContains(response, "rating-badge")

    @patch("catalog.views.tmdb.get_movie")
    def test_viewing_unstored_title_does_not_create_it(self, mock_get_movie, _config):
        mock_get_movie.return_value = {**self.DUNE, "tmdb_id": 5}
        self.client.get(reverse("catalog:detail", args=["movie", 5]))
        self.assertFalse(MediaItem.objects.filter(tmdb_id=5).exists())

    @patch("catalog.views.tmdb.get_movie", side_effect=tmdb.TMDBUnavailable("down"))
    def test_outage_fallback_keeps_status_pill_and_rating(self, _get_movie, _config):
        response = self.client.get(reverse("catalog:detail", args=["movie", 693134]))
        self.assertContains(response, "Full details are unavailable right now")
        self.assertContains(response, "★ 9")

    @patch("catalog.views.tmdb.get_movie", side_effect=tmdb.TMDBUnavailable("down"))
    def test_failed_fetch_leaves_stale_copy_untouched(self, _get_movie, _config):
        old = timezone.now() - timedelta(days=60)
        MediaItem.objects.filter(tmdb_id=693134).update(last_fetched_at=old)
        self.client.get(reverse("catalog:detail", args=["movie", 693134]))
        self.assertEqual(MediaItem.objects.get(tmdb_id=693134).last_fetched_at, old)

    def test_unknown_media_type_returns_404(self, _config):
        self.assertEqual(self.client.get("/title/person/1/").status_code, 404)

    def test_detail_requires_login(self, _config):
        self.client.logout()
        response = self.client.get(reverse("catalog:detail", args=["movie", 693134]))
        self.assertTrue(response["Location"].startswith("/accounts/login/"))

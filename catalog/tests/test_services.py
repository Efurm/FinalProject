from datetime import date
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone

from catalog import tmdb
from catalog.models import MediaItem
from catalog.services import get_or_create_media_item

DUNE_DETAILS = {
    "media_type": "movie",
    "tmdb_id": 693134,
    "title": "Dune: Part Two",
    "year": "2024",
    "release_date": "2024-02-27",
    "poster_path": "/6izwz7rsy95ARzTR3poZ8H6c5pp.jpg",
    "is_anime": False,
    "overview": "Paul Atreides unites with Chani...",
    "genres": ["Science Fiction", "Adventure"],
    "runtime": 167,
    "number_of_seasons": None,
}


class GetOrCreateMediaItemTests(TestCase):
    """Title data comes from TMDB on the server; stored titles never need TMDB (outage rule)."""

    @patch("catalog.services.tmdb.get_movie")
    def test_uses_stored_title_creates_new_from_tmdb_and_fails_cleanly_when_tmdb_down(self, mock_get_movie):
        mock_get_movie.return_value = DUNE_DETAILS

        # 1. A stored title is returned without contacting TMDB.
        stored = MediaItem.objects.create(
            media_type="movie", tmdb_id=872585, title="Oppenheimer",
            poster_path="/opp.jpg", last_fetched_at=timezone.now(),
        )
        self.assertEqual(get_or_create_media_item("movie", 872585), stored)
        mock_get_movie.assert_not_called()

        # 2. A new title is created from TMDB's details.
        created = get_or_create_media_item("movie", 693134)
        mock_get_movie.assert_called_once_with(693134)
        self.assertEqual(
            (created.title, created.poster_path, created.release_date, created.is_anime),
            ("Dune: Part Two", "/6izwz7rsy95ARzTR3poZ8H6c5pp.jpg", date(2024, 2, 27), False),
        )

        # 3. TMDB down for a new title: TMDBUnavailable, and nothing is created.
        mock_get_movie.side_effect = tmdb.TMDBUnavailable("TMDB returned 500")
        with self.assertRaises(tmdb.TMDBUnavailable):
            get_or_create_media_item("movie", 792307)
        self.assertFalse(MediaItem.objects.filter(tmdb_id=792307).exists())


class MissingOrBadDatesTests(TestCase):
    @patch("catalog.services.tmdb.get_tv")
    def test_missing_or_malformed_release_date_is_stored_empty(self, mock_get_tv):
        for tmdb_id, release_date in ((1, ""), (2, "not-a-date")):
            with self.subTest(release_date=release_date):
                mock_get_tv.return_value = {**DUNE_DETAILS, "media_type": "tv", "tmdb_id": tmdb_id,
                                            "release_date": release_date, "poster_path": None}
                item = get_or_create_media_item("tv", tmdb_id)
                self.assertIsNone(item.release_date)
                self.assertEqual(item.year, "")
                self.assertEqual(item.poster_path, "")


class LabelTests(TestCase):
    def test_media_item_and_watch_entry_labels(self):
        from django.contrib.auth import get_user_model

        from tracking.models import WatchEntry

        item = MediaItem.objects.create(media_type="movie", tmdb_id=693134, title="Dune: Part Two",
                                        release_date=date(2024, 2, 27), last_fetched_at=timezone.now())
        user = get_user_model().objects.create_user(username="MayaChen", password="pw-12345-abc")
        entry = WatchEntry.objects.create(user=user, media_item=item, status="completed")
        self.assertEqual(str(item), "Dune: Part Two (Movie)")
        self.assertEqual(item.year, "2024")
        self.assertEqual(str(entry), "MayaChen · Dune: Part Two (Movie) · completed")

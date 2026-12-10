from contextlib import ExitStack
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalog import tmdb
from catalog.models import MediaItem
from tracking.models import WatchEntry

User = get_user_model()

TMDB_FUNCTIONS = ["search", "get_movie", "get_tv", "get_configuration", "trending", "discover", "discover_anime"]


class OutageRuleTests(TestCase):
    """PRD story 25: only search, browse and detail use TMDB; every other page keeps working."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        item = MediaItem.objects.create(media_type="tv", tmdb_id=126308, title="Shōgun", last_fetched_at=timezone.now())
        WatchEntry.objects.create(user=cls.user, media_item=item, status="watching")

    def test_dashboard_and_my_titles_work_with_every_tmdb_function_failing(self):
        self.client.force_login(self.user)
        with ExitStack() as stack:
            mocks = [stack.enter_context(patch(f"catalog.tmdb.{name}", side_effect=tmdb.TMDBUnavailable("down")))
                     for name in TMDB_FUNCTIONS]
            for url in (reverse("core:home"), reverse("tracking:my_titles")):
                with self.subTest(page=url):
                    response = self.client.get(url)
                    self.assertEqual(response.status_code, 200)
                    self.assertContains(response, "Shōgun")
            # A status change on a stored title needs no TMDB either.
            self.client.post(reverse("tracking:set_status", args=["tv", 126308]), {"status": "completed"})
            self.assertEqual(WatchEntry.objects.get().status, "completed")
        for mock in mocks:
            mock.assert_not_called()


class TitleLinksTests(TestCase):
    """Every title links to its detail page (search rows are covered in catalog tests)."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        watching = MediaItem.objects.create(media_type="tv", tmdb_id=126308, title="Shōgun", last_fetched_at=timezone.now())
        done = MediaItem.objects.create(media_type="movie", tmdb_id=693134, title="Dune", last_fetched_at=timezone.now())
        WatchEntry.objects.create(user=cls.user, media_item=watching, status="watching")
        WatchEntry.objects.create(user=cls.user, media_item=done, status="completed", completed_at=timezone.now())

    def test_dashboard_and_my_titles_link_to_detail_pages(self):
        self.client.force_login(self.user)
        dashboard = self.client.get(reverse("core:home")).content.decode()
        self.assertGreaterEqual(dashboard.count('href="/title/tv/126308/"'), 3)  # poster, title, My titles row
        self.assertIn('href="/title/movie/693134/"', dashboard)  # Recently completed
        my_titles = self.client.get(reverse("tracking:my_titles")).content.decode()
        self.assertIn('href="/title/tv/126308/"', my_titles)

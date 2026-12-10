from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


def page_of(title, media_type="tv", is_anime=False):
    return {
        "results": [{"media_type": media_type, "tmdb_id": 1, "title": title, "year": "2024",
                     "poster_path": None, "is_anime": is_anime}],
        "page": 1,
        "total_pages": 1,
    }


@patch("catalog.views.tmdb.get_configuration")  # keep the test offline
@patch("catalog.views.tmdb.discover_anime", side_effect=lambda media_type, page: page_of(f"Anime {media_type}", media_type, True))
@patch("catalog.views.tmdb.discover", side_effect=lambda media_type, page: page_of(f"Popular {media_type}", media_type))
@patch("catalog.views.tmdb.trending", side_effect=lambda page: page_of("Trending title"))
class BrowseTabsShowTheRightListTests(TestCase):
    """PRD story 21: All = trending, Movies/TV = popular, Anime = Japanese animation (TV or movies)."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="MayaChen", password="pw-12345-abc")

    def setUp(self):
        self.client.force_login(self.user)

    def test_each_tab_shows_its_own_list(self, trending, discover, discover_anime, _config):
        url = reverse("catalog:browse")
        expected = [
            ("", "Trending title"),                    # no tab: All
            ("?tab=all", "Trending title"),
            ("?tab=movie", "Popular movie"),
            ("?tab=tv", "Popular tv"),
            ("?tab=anime", "Anime tv"),                # Anime starts on TV
            ("?tab=anime&type=movie", "Anime movie"),  # toggle to Movies
        ]
        for query, title in expected:
            with self.subTest(query=query or "(none)"):
                self.assertContains(self.client.get(url + query), title)

        discover.assert_any_call("movie", 1)
        discover.assert_any_call("tv", 1)
        discover_anime.assert_any_call("tv", 1)
        discover_anime.assert_any_call("movie", 1)


@patch("catalog.views.tmdb.get_configuration")
class BrowsePageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="MayaChen", password="pw-12345-abc")

    def setUp(self):
        self.client.force_login(self.user)

    @patch("catalog.views.tmdb.trending", return_value=page_of("Trending title"))
    def test_htmx_tab_request_returns_only_browse_content(self, _trending, _config):
        response = self.client.get(reverse("catalog:browse") + "?tab=all", headers={"HX-Request": "true"})
        html = response.content.decode()
        self.assertNotIn("<html", html)
        self.assertIn("Trending title", html)
        self.assertIn("HX-Request", response["Vary"])

    @patch("catalog.views.tmdb.trending", return_value=page_of("Trending title"))
    def test_full_page_has_tabs_that_push_url(self, _trending, _config):
        response = self.client.get(reverse("catalog:browse"))
        self.assertTemplateUsed(response, "base.html")
        self.assertContains(response, 'hx-get="/browse/?tab=anime"')
        self.assertContains(response, 'hx-push-url="true"')

    @patch("catalog.views.tmdb.discover_anime", return_value=page_of("Frieren", is_anime=True))
    def test_anime_tab_shows_tv_movies_toggle(self, _anime, _config):
        html = self.client.get(reverse("catalog:browse") + "?tab=anime").content.decode()
        self.assertIn('data-type="tv"', html)
        self.assertIn('data-type="movie"', html)
        self.assertRegex(html, r'class="on" data-type="tv"')

    @patch("catalog.views.tmdb.discover", return_value={**page_of("Popular movie", "movie"), "page": 2, "total_pages": 4})
    def test_paging_passes_page_and_links_keep_tab(self, mock_discover, _config):
        html = self.client.get(reverse("catalog:browse") + "?tab=movie&page=2").content.decode()
        mock_discover.assert_called_once_with("movie", 2)
        self.assertIn("Page 2 of 4", html)
        self.assertIn("/browse/?tab=movie&page=1", html)
        self.assertIn("/browse/?tab=movie&page=3", html)

    @patch("catalog.views.tmdb.discover_anime", return_value={**page_of("Anime movie", "movie", True), "total_pages": 2})
    def test_anime_paging_keeps_type(self, _anime, _config):
        html = self.client.get(reverse("catalog:browse") + "?tab=anime&type=movie").content.decode()
        self.assertIn("/browse/?tab=anime&type=movie&page=2", html)

    @patch("catalog.views.tmdb.trending", return_value=page_of("Trending title"))
    def test_unknown_tab_and_type_fall_back(self, mock_trending, _config):
        self.assertContains(self.client.get(reverse("catalog:browse") + "?tab=bogus"), "Trending title")
        with patch("catalog.views.tmdb.discover_anime", return_value=page_of("x")) as mock_anime:
            self.client.get(reverse("catalog:browse") + "?tab=anime&type=bogus")
            mock_anime.assert_called_once_with("tv", 1)

    @patch("catalog.views.tmdb.trending")
    def test_tmdb_down_shows_friendly_message(self, mock_trending, _config):
        from catalog import tmdb
        mock_trending.side_effect = tmdb.TMDBUnavailable("down")
        response = self.client.get(reverse("catalog:browse"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Browse is unavailable right now")

    @patch("catalog.views.tmdb.trending")
    def test_grid_shows_posters_detail_links_and_own_status(self, mock_trending, _config):
        from django.utils import timezone

        from catalog.models import MediaItem
        from tracking.models import WatchEntry

        item = MediaItem.objects.create(media_type="tv", tmdb_id=1, title="Shōgun", last_fetched_at=timezone.now())
        WatchEntry.objects.create(user=self.user, media_item=item, status="watching")
        mock_trending.return_value = page_of("Shōgun")
        html = self.client.get(reverse("catalog:browse")).content.decode()
        self.assertIn('href="/title/tv/1/"', html)
        self.assertIn('class="pill watching"', html)

    @patch("catalog.views.tmdb.trending", return_value=page_of("x"))
    def test_sidebar_browse_link_is_enabled_and_active(self, _trending, _config):
        self.assertContains(self.client.get(reverse("catalog:browse")), '<a href="/browse/" class="on">')

    def test_browse_requires_login(self, _config):
        self.client.logout()
        self.assertTrue(self.client.get(reverse("catalog:browse"))["Location"].startswith("/accounts/login/"))

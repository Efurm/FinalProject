from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from catalog import tmdb

User = get_user_model()


def make_results(count):
    return [
        {
            "media_type": "tv",
            "tmdb_id": 1000 + i,
            "title": f"Result {i}",
            "year": "2023",
            "poster_path": f"/poster{i}.jpg",
            "is_anime": False,
        }
        for i in range(count)
    ]


class OneSearchViewTwoResponsesTests(TestCase):
    """PRD stories 16-18: the same /search/ URL gives the dropdown fragment to htmx
    and the full, bookmarkable results page to a normal request."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="MayaChen", password="Watch-party-2026!")

    def setUp(self):
        self.client.force_login(self.user)

    @patch("catalog.views.tmdb.get_configuration")  # keep the test offline
    @patch("catalog.views.tmdb.search")
    def test_htmx_gets_dropdown_fragment_and_normal_request_gets_full_page(self, mock_search, _config):
        mock_search.return_value = {"results": make_results(10), "page": 1, "total_pages": 2}
        url = reverse("catalog:search") + "?q=frieren"

        dropdown = self.client.get(url, headers={"HX-Request": "true"})
        dropdown_html = dropdown.content.decode()
        self.assertNotIn("<html", dropdown_html)
        self.assertEqual(dropdown_html.count('class="result"'), 8)
        self.assertIn('href="/search/?q=frieren"', dropdown_html)  # "See all results"

        full = self.client.get(url)
        full_html = full.content.decode()
        self.assertIn("<html", full_html)
        self.assertTemplateUsed(full, "base.html")
        self.assertEqual(full_html.count('class="result"'), 10)
        self.assertIn("page=2", full_html)  # "Next" link


@patch("catalog.views.tmdb.get_configuration")  # keep every view test offline
class SearchViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="MayaChen", password="Watch-party-2026!")

    def setUp(self):
        self.client.force_login(self.user)

    @patch("catalog.views.tmdb.search")
    def test_response_varies_on_hx_request(self, mock_search, _config):
        mock_search.return_value = {"results": [], "page": 1, "total_pages": 1}
        response = self.client.get(reverse("catalog:search") + "?q=frieren")
        self.assertIn("HX-Request", response["Vary"])

    @patch("catalog.views.tmdb.search")
    def test_empty_query_gives_empty_fragment_and_prompt_page_without_calling_tmdb(self, mock_search, _config):
        fragment = self.client.get(reverse("catalog:search") + "?q=", headers={"HX-Request": "true"})
        self.assertEqual(fragment.content.decode().strip(), "")
        page = self.client.get(reverse("catalog:search"))
        self.assertContains(page, "Search for a title")
        mock_search.assert_not_called()

    @patch("catalog.views.tmdb.search", side_effect=tmdb.TMDBUnavailable("TMDB returned 401"))
    def test_tmdb_down_shows_friendly_message_in_both_modes(self, _search, _config):
        url = reverse("catalog:search") + "?q=frieren"
        for headers in ({"HX-Request": "true"}, {}):
            with self.subTest(htmx=bool(headers)):
                response = self.client.get(url, headers=headers)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "Search is unavailable right now. Try again in a minute.")

    @patch("catalog.views.tmdb.search")
    def test_configuration_failure_does_not_hide_results(self, mock_search, mock_config):
        mock_search.return_value = {"results": make_results(2), "page": 1, "total_pages": 1}
        mock_config.side_effect = tmdb.TMDBUnavailable("config down")
        response = self.client.get(reverse("catalog:search") + "?q=frieren")
        self.assertContains(response, "Result 0")
        self.assertNotContains(response, "Search is unavailable")

    @patch("catalog.views.tmdb.search")
    def test_result_rows_show_poster_title_year_and_type(self, mock_search, _config):
        mock_search.return_value = {
            "results": [
                {"media_type": "tv", "tmdb_id": 209867, "title": "Frieren: Beyond Journey's End",
                 "year": "2023", "poster_path": "/frieren.jpg", "is_anime": True},
                {"media_type": "movie", "tmdb_id": 693134, "title": "Dune: Part Two",
                 "year": "2024", "poster_path": "/dune.jpg", "is_anime": False},
                {"media_type": "tv", "tmdb_id": 136315, "title": "The Bear",
                 "year": "2022", "poster_path": None, "is_anime": False},
            ],
            "page": 1, "total_pages": 1,
        }
        response = self.client.get(reverse("catalog:search") + "?q=x", headers={"HX-Request": "true"})
        html = response.content.decode()
        self.assertIn("Frieren: Beyond Journey&#x27;s End", html)
        self.assertIn("https://image.tmdb.org/t/p/w92/frieren.jpg", html)
        self.assertIn("2023", html)
        self.assertIn('<span class="type anime">Anime</span>', html)
        self.assertIn('<span class="type">Movie</span>', html)
        self.assertIn('<span class="type">TV</span>', html)

    @patch("catalog.views.tmdb.search")
    def test_titles_from_tmdb_are_escaped(self, mock_search, _config):
        mock_search.return_value = {
            "results": [{"media_type": "movie", "tmdb_id": 1, "title": "<script>alert(1)</script>",
                         "year": "", "poster_path": None, "is_anime": False}],
            "page": 1, "total_pages": 1,
        }
        response = self.client.get(reverse("catalog:search") + "?q=x")
        self.assertNotContains(response, "<script>alert(1)</script>")
        self.assertContains(response, "&lt;script&gt;")

    @patch("catalog.views.tmdb.search")
    def test_full_page_passes_page_number_and_shows_previous_link(self, mock_search, _config):
        mock_search.return_value = {"results": make_results(3), "page": 2, "total_pages": 3}
        response = self.client.get(reverse("catalog:search") + "?q=frieren&page=2")
        mock_search.assert_called_once_with("frieren", 2)
        self.assertContains(response, "page=1")
        self.assertContains(response, "page=3")

    @patch("catalog.views.tmdb.search")
    def test_bad_page_number_falls_back_to_page_one(self, mock_search, _config):
        mock_search.return_value = {"results": [], "page": 1, "total_pages": 1}
        self.client.get(reverse("catalog:search") + "?q=frieren&page=abc")
        mock_search.assert_called_once_with("frieren", 1)

    @patch("catalog.views.tmdb.search")
    def test_search_box_appears_for_logged_in_users_without_push_url(self, mock_search, _config):
        response = self.client.get(reverse("core:home"))
        html = response.content.decode()
        self.assertIn('hx-get="/search/"', html)
        self.assertIn('hx-trigger="input changed delay:500ms"', html)
        self.assertIn('hx-target="#search-dropdown"', html)
        self.assertNotIn("hx-push-url", html)
        self.assertIn('action="/search/"', html)


class SearchLoginRequiredTests(TestCase):
    def test_logged_out_search_redirects_to_login(self):
        response = self.client.get(reverse("catalog:search") + "?q=frieren")
        self.assertRedirects(response, "/accounts/login/?next=/search/%3Fq%3Dfrieren", fetch_redirect_response=False)

    def test_logged_out_pages_have_no_search_box(self):
        self.assertNotContains(self.client.get(reverse("core:home")), 'id="search-dropdown"')


@patch("catalog.views.tmdb.get_configuration")
class SearchShowsStatusTests(TestCase):
    """Search rows show the user's existing status as a pill (PRD story 27)."""

    @classmethod
    def setUpTestData(cls):
        from django.utils import timezone

        from catalog.models import MediaItem
        from tracking.models import WatchEntry

        cls.user = User.objects.create_user(username="MayaChen", password="Watch-party-2026!")
        other = User.objects.create_user(username="sam", password="Watch-party-2026!")
        shogun = MediaItem.objects.create(media_type="tv", tmdb_id=126308, title="Shōgun", last_fetched_at=timezone.now())
        WatchEntry.objects.create(user=cls.user, media_item=shogun, status="watching")
        bear = MediaItem.objects.create(media_type="tv", tmdb_id=136315, title="The Bear", last_fetched_at=timezone.now())
        WatchEntry.objects.create(user=other, media_item=bear, status="completed")  # not Maya's

    def setUp(self):
        self.client.force_login(self.user)

    @patch("catalog.views.tmdb.search")
    def test_rows_show_own_status_or_track(self, mock_search, _config):
        mock_search.return_value = {
            "results": [
                {"media_type": "tv", "tmdb_id": 126308, "title": "Shōgun", "year": "2024", "poster_path": None, "is_anime": False},
                {"media_type": "tv", "tmdb_id": 136315, "title": "The Bear", "year": "2022", "poster_path": None, "is_anime": False},
                {"media_type": "movie", "tmdb_id": 126308, "title": "Same ID, a movie", "year": "2020", "poster_path": None, "is_anime": False},
            ],
            "page": 1, "total_pages": 1,
        }
        html = self.client.get(reverse("catalog:search") + "?q=x", headers={"HX-Request": "true"}).content.decode()
        self.assertEqual(html.count('class="pill watching"'), 1)
        self.assertEqual(html.count('class="pill none"'), 2)  # The Bear (only Sam's) and the movie
        self.assertIn('hx-post="/titles/tv/126308/status/"', html)


@patch("catalog.views.tmdb.get_configuration")
class SearchLinksTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="MayaChen", password="Watch-party-2026!")

    @patch("catalog.views.tmdb.search")
    def test_search_rows_link_to_detail_page(self, mock_search, _config):
        self.client.force_login(self.user)
        mock_search.return_value = {"results": make_results(1), "page": 1, "total_pages": 1}
        self.assertContains(self.client.get(reverse("catalog:search") + "?q=x"), 'href="/title/tv/1000/"')

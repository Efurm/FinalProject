from unittest.mock import patch

import httpx
from django.core.cache import cache
from django.test import SimpleTestCase, override_settings

from catalog import tmdb

# Shaped like a real TMDB /search/multi response.
SEARCH_MULTI_RESPONSE = {
    "page": 1,
    "total_pages": 3,
    "results": [
        {
            "media_type": "movie",
            "id": 372058,
            "title": "Your Name.",
            "release_date": "2016-08-26",
            "poster_path": "/q719jXXEzOoYaps6babgKnONONX.jpg",
            "genre_ids": [16, 10749, 18],
            "original_language": "ja",
        },
        {
            "media_type": "tv",
            "id": 209867,
            "name": "Frieren: Beyond Journey's End",
            "first_air_date": "2023-09-29",
            "poster_path": "/dqZENchTd7lp5zht7BdlqM7RBhD.jpg",
            "genre_ids": [16, 10759, 10765],
            "origin_country": ["JP"],
            "original_language": "ja",
        },
        {
            "media_type": "person",
            "id": 1190668,
            "name": "Mone Kamishiraishi",
            "profile_path": "/abc.jpg",
        },
    ],
}


def fake_response(payload, status=200):
    return httpx.Response(status, json=payload, request=httpx.Request("GET", "https://tmdb.test"))


class SearchReturnsWatchableTitlesTests(SimpleTestCase):
    """PRD stories 19 and 20: no people in results; each result has the fields the UI needs."""

    def setUp(self):
        cache.clear()

    @patch("catalog.tmdb.httpx.Client.get")
    def test_search_drops_people_and_returns_simple_title_dicts(self, mock_get):
        mock_get.return_value = fake_response(SEARCH_MULTI_RESPONSE)

        data = tmdb.search("your name")

        self.assertEqual(
            data["results"],
            [
                {
                    "media_type": "movie",
                    "tmdb_id": 372058,
                    "title": "Your Name.",
                    "year": "2016",
                    "poster_path": "/q719jXXEzOoYaps6babgKnONONX.jpg",
                    "is_anime": True,
                },
                {
                    "media_type": "tv",
                    "tmdb_id": 209867,
                    "title": "Frieren: Beyond Journey's End",
                    "year": "2023",
                    "poster_path": "/dqZENchTd7lp5zht7BdlqM7RBhD.jpg",
                    "is_anime": True,
                },
            ],
        )
        self.assertEqual((data["page"], data["total_pages"]), (1, 3))


class TMDBFailuresBecomeUnavailableTests(SimpleTestCase):
    """PRD story 23: any TMDB failure becomes TMDBUnavailable, which views show as a friendly message."""

    def setUp(self):
        cache.clear()

    def test_timeouts_connection_errors_and_error_responses_raise_tmdb_unavailable(self):
        request = httpx.Request("GET", "https://tmdb.test")
        failures = {
            "timeout": httpx.ReadTimeout("timed out", request=request),
            "connection error": httpx.ConnectError("no route", request=request),
            "429 rate limited": fake_response({"status_message": "Too many requests"}, status=429),
            "500 server error": fake_response({}, status=500),
            "401 bad token": fake_response({"status_message": "Invalid API key"}, status=401),
        }
        for name, failure in failures.items():
            with self.subTest(failure=name), patch("catalog.tmdb.httpx.Client.get") as mock_get:
                if isinstance(failure, Exception):
                    mock_get.side_effect = failure
                else:
                    mock_get.return_value = failure

                try:
                    tmdb.search("frieren")
                    raised = None
                except Exception as exc:  # record whatever happens, then assert on it
                    raised = exc

                self.assertIsInstance(raised, tmdb.TMDBUnavailable)


class SearchRequestTests(SimpleTestCase):
    """The request TMDB receives: Bearer token, no adult titles, English."""

    def setUp(self):
        cache.clear()

    @override_settings(TMDB_TOKEN="test-token", TMDB_BASE_URL="https://api.themoviedb.org/3")
    def test_search_sends_bearer_token_and_expected_parameters(self):
        captured = []

        def handler(request):
            captured.append(request)
            return httpx.Response(200, json={"page": 1, "total_pages": 1, "results": []})

        real_client = httpx.Client

        def client_with_mock_transport(**kwargs):
            return real_client(transport=httpx.MockTransport(handler), **kwargs)

        with patch("catalog.tmdb.httpx.Client", side_effect=client_with_mock_transport):
            tmdb.search("frieren", page=2)

        request = captured[0]
        self.assertEqual(request.headers["Authorization"], "Bearer test-token")
        self.assertEqual(request.url.path, "/3/search/multi")
        self.assertEqual(request.url.params["query"], "frieren")
        self.assertEqual(request.url.params["page"], "2")
        self.assertEqual(request.url.params["include_adult"], "false")
        self.assertEqual(request.url.params["language"], "en-US")


class AnimeRuleTests(SimpleTestCase):
    def test_japanese_animated_tv_show_is_anime(self):
        self.assertTrue(tmdb.is_anime({"genre_ids": [16, 18], "origin_country": ["JP"]}))

    def test_japanese_animated_movie_is_anime_by_language(self):
        self.assertTrue(tmdb.is_anime({"genre_ids": [16], "original_language": "ja"}))

    def test_japanese_live_action_film_is_not_anime(self):
        # Like Godzilla Minus One: Japanese, but not Animation.
        self.assertFalse(tmdb.is_anime({"genre_ids": [878, 27, 18], "original_language": "ja"}))

    def test_non_japanese_animation_is_not_anime(self):
        self.assertFalse(tmdb.is_anime({"genre_ids": [16], "origin_country": ["US"], "original_language": "en"}))


class CachingTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    @patch("catalog.tmdb.httpx.Client.get")
    def test_repeated_identical_search_uses_cache(self, mock_get):
        mock_get.return_value = fake_response(SEARCH_MULTI_RESPONSE)
        first = tmdb.search("Frieren")
        second = tmdb.search("frieren")  # capitals don't matter for the cache
        self.assertEqual(first, second)
        self.assertEqual(mock_get.call_count, 1)

    @patch("catalog.tmdb.httpx.Client.get")
    def test_different_page_is_a_separate_request(self, mock_get):
        mock_get.return_value = fake_response(SEARCH_MULTI_RESPONSE)
        tmdb.search("frieren", page=1)
        tmdb.search("frieren", page=2)
        self.assertEqual(mock_get.call_count, 2)

    @patch("catalog.tmdb.httpx.Client.get")
    def test_failures_are_not_cached(self, mock_get):
        mock_get.return_value = fake_response({}, status=500)
        with self.assertRaises(tmdb.TMDBUnavailable):
            tmdb.search("frieren")
        mock_get.return_value = fake_response(SEARCH_MULTI_RESPONSE)
        self.assertEqual(len(tmdb.search("frieren")["results"]), 2)

    @patch("catalog.tmdb.httpx.Client.get")
    def test_configuration_is_fetched_once_and_cached(self, mock_get):
        mock_get.return_value = fake_response(
            {"images": {"secure_base_url": "https://image.tmdb.org/t/p/", "poster_sizes": ["w92", "w185"]}}
        )
        self.assertIsNone(tmdb.cached_configuration())
        config = tmdb.get_configuration()
        tmdb.get_configuration()
        self.assertEqual(config["secure_base_url"], "https://image.tmdb.org/t/p/")
        self.assertEqual(tmdb.cached_configuration(), config)
        self.assertEqual(mock_get.call_count, 1)


class DetailsTests(SimpleTestCase):
    """get_movie / get_tv: details in the simple title format, plus extra fields."""

    def setUp(self):
        cache.clear()

    @patch("catalog.tmdb.httpx.Client.get")
    def test_get_tv_maps_details_and_detects_anime_from_genre_objects(self, mock_get):
        mock_get.return_value = fake_response({
            "id": 209867, "name": "Frieren: Beyond Journey's End", "first_air_date": "2023-09-29",
            "poster_path": "/frieren.jpg", "overview": "An elf mage...",
            "genres": [{"id": 16, "name": "Animation"}, {"id": 10765, "name": "Sci-Fi & Fantasy"}],
            "origin_country": ["JP"], "original_language": "ja", "number_of_seasons": 2,
        })
        details = tmdb.get_tv(209867)
        self.assertEqual(mock_get.call_args.args[0], "/tv/209867")
        self.assertEqual(details["title"], "Frieren: Beyond Journey's End")
        self.assertEqual(details["release_date"], "2023-09-29")
        self.assertTrue(details["is_anime"])
        self.assertEqual(details["genres"], ["Animation", "Sci-Fi & Fantasy"])
        self.assertEqual(details["number_of_seasons"], 2)

    @patch("catalog.tmdb.httpx.Client.get")
    def test_get_movie_maps_details_and_is_cached(self, mock_get):
        mock_get.return_value = fake_response({
            "id": 693134, "title": "Dune: Part Two", "release_date": "2024-02-27",
            "poster_path": "/dune.jpg", "genres": [{"id": 878, "name": "Science Fiction"}],
            "origin_country": ["US"], "original_language": "en", "runtime": 167,
        })
        first = tmdb.get_movie(693134)
        tmdb.get_movie(693134)
        self.assertEqual(mock_get.call_args.args[0], "/movie/693134")
        self.assertEqual((first["title"], first["year"], first["runtime"], first["is_anime"]),
                         ("Dune: Part Two", "2024", 167, False))
        self.assertEqual(mock_get.call_count, 1)

    @patch("catalog.tmdb.httpx.Client.get")
    def test_details_failure_raises_unavailable(self, mock_get):
        mock_get.return_value = fake_response({}, status=404)
        with self.assertRaises(tmdb.TMDBUnavailable):
            tmdb.get_movie(1)


class BrowseClientTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    @patch("catalog.tmdb.httpx.Client.get")
    def test_trending_drops_people_and_uses_weekly_endpoint(self, mock_get):
        mock_get.return_value = fake_response(SEARCH_MULTI_RESPONSE)
        data = tmdb.trending()
        self.assertEqual(mock_get.call_args.args[0], "/trending/all/week")
        self.assertEqual([r["media_type"] for r in data["results"]], ["movie", "tv"])

    @patch("catalog.tmdb.httpx.Client.get")
    def test_discover_popular_sets_media_type_and_sorts_by_popularity(self, mock_get):
        mock_get.return_value = fake_response({"page": 1, "total_pages": 9, "results": [
            {"id": 693134, "title": "Dune: Part Two", "release_date": "2024-02-27", "genre_ids": [878]}]})
        data = tmdb.discover("movie")
        path, params = mock_get.call_args.args[0], mock_get.call_args.kwargs["params"]
        self.assertEqual(path, "/discover/movie")
        self.assertEqual((params["sort_by"], params["include_adult"]), ("popularity.desc", "false"))
        self.assertEqual(data["results"][0]["media_type"], "movie")
        self.assertEqual(data["total_pages"], 9)

    @patch("catalog.tmdb.httpx.Client.get")
    def test_discover_anime_filters_animation_from_japan(self, mock_get):
        mock_get.return_value = fake_response({"page": 1, "total_pages": 1, "results": [
            {"id": 209867, "name": "Frieren", "first_air_date": "2023-09-29",
             "genre_ids": [16], "origin_country": ["JP"]}]})
        data = tmdb.discover_anime("tv")
        path, params = mock_get.call_args.args[0], mock_get.call_args.kwargs["params"]
        self.assertEqual(path, "/discover/tv")
        self.assertEqual((params["with_genres"], params["with_origin_country"]), (16, "JP"))
        self.assertTrue(data["results"][0]["is_anime"])

    @patch("catalog.tmdb.httpx.Client.get")
    def test_browse_lists_are_cached_per_type_and_page(self, mock_get):
        mock_get.return_value = fake_response({"page": 1, "total_pages": 1, "results": []})
        tmdb.discover("movie"); tmdb.discover("movie"); tmdb.discover("tv"); tmdb.discover("movie", 2)
        self.assertEqual(mock_get.call_count, 3)

    @patch("catalog.tmdb.httpx.Client.get")
    def test_browse_failures_raise_unavailable(self, mock_get):
        mock_get.return_value = fake_response({}, status=503)
        for call in (tmdb.trending, lambda: tmdb.discover("tv"), lambda: tmdb.discover_anime("movie")):
            with self.subTest(call=call), self.assertRaises(tmdb.TMDBUnavailable):
                call()

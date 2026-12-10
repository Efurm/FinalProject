from django.core.cache import cache
from django.test import SimpleTestCase

from catalog import tmdb
from catalog.templatetags.catalog_tags import POSTER_PLACEHOLDER, tmdb_image


class TmdbImageFilterTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def test_builds_url_from_cached_configuration(self):
        cache.set(tmdb.CONFIGURATION_CACHE_KEY, {"secure_base_url": "https://image.tmdb.org/t/p/"})
        self.assertEqual(tmdb_image("/abc.jpg", "w185"), "https://image.tmdb.org/t/p/w185/abc.jpg")

    def test_uses_documented_base_url_when_nothing_cached(self):
        # Never contacts TMDB itself, so pages keep working during an outage.
        self.assertEqual(tmdb_image("/abc.jpg", "w92"), "https://image.tmdb.org/t/p/w92/abc.jpg")

    def test_missing_poster_gives_placeholder(self):
        self.assertEqual(tmdb_image(None), POSTER_PLACEHOLDER)
        self.assertEqual(tmdb_image(""), POSTER_PLACEHOLDER)

"""The TMDB client: the only code in Watchparty that talks to TMDB.

Uses TMDB API v3 with the Read Access Token sent as a Bearer header.
See CLAUDE.md, "API integration conventions".
"""

import hashlib
import logging

import httpx
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

ANIMATION_GENRE_ID = 16
WATCHABLE_MEDIA_TYPES = ("movie", "tv")
# A TMDB id as accepted from the browser: plain digits, at most 10 (real ids are far shorter).
# Longer numbers can't be stored by SQLite, and "²" passes str.isdigit() but not int().
TMDB_ID_PATTERN = r"[0-9]{1,10}"

SEARCH_CACHE_SECONDS = 10 * 60
DETAILS_CACHE_SECONDS = 24 * 60 * 60
CONFIGURATION_CACHE_SECONDS = 7 * 24 * 60 * 60
CONFIGURATION_CACHE_KEY = "tmdb:configuration"


class TMDBUnavailable(Exception):
    """TMDB couldn't be used right now (timeout, connection error or error response)."""


def is_anime(result):
    """The project's anime rule: Animation genre and Japanese (origin country JP or language ja)."""
    # Search results list genre IDs; detail responses list genre objects.
    genres = result.get("genre_ids") or [genre["id"] for genre in result.get("genres", [])]
    japanese = "JP" in result.get("origin_country", []) or result.get("original_language") == "ja"
    return ANIMATION_GENRE_ID in genres and japanese


def _to_title(result, media_type):
    """Convert one TMDB movie or TV result into Watchparty's simple title format."""
    date = result.get("release_date") or result.get("first_air_date") or ""
    return {
        "media_type": media_type,
        "tmdb_id": result["id"],
        "title": result.get("title") or result.get("name") or "",
        "year": date[:4],
        "poster_path": result.get("poster_path"),
        "is_anime": is_anime(result),
    }


def _get(path, params=None):
    """GET a TMDB endpoint and return its JSON.

    Any failure (timeout, connection problem, or an unsuccessful response such
    as 401, 429 or 5xx) raises TMDBUnavailable. The real reason goes to the log.
    No automatic retries (see CLAUDE.md).
    """
    try:
        with httpx.Client(
            base_url=settings.TMDB_BASE_URL,
            headers={"Authorization": f"Bearer {settings.TMDB_TOKEN}"},
            timeout=10,
        ) as client:
            response = client.get(path, params=params)
            response.raise_for_status()
            return response.json()
    except httpx.HTTPStatusError as exc:
        logger.warning("TMDB %s returned %s", path, exc.response.status_code)
        raise TMDBUnavailable(f"TMDB returned {exc.response.status_code}") from exc
    except httpx.HTTPError as exc:
        logger.warning("TMDB %s failed: %s", path, exc.__class__.__name__)
        raise TMDBUnavailable(str(exc)) from exc


def _cache_key(*parts):
    # Hash so any query text makes a short, safe cache key.
    digest = hashlib.sha256("|".join(str(p) for p in parts).encode()).hexdigest()
    return f"tmdb:{parts[0]}:{digest}"


def search(query, page=1):
    """Search movies and TV shows (people and adult titles are excluded).

    Returns {"results": [title dicts], "page": n, "total_pages": n}.
    Cached for about 10 minutes. Raises TMDBUnavailable on failure (failures aren't cached).
    """

    def fetch():
        data = _get(
            "/search/multi",
            {"query": query, "page": page, "include_adult": "false", "language": "en-US"},
        )
        return {
            "results": [
                _to_title(result, result["media_type"])
                for result in data.get("results", [])
                if result.get("media_type") in WATCHABLE_MEDIA_TYPES
            ],
            "page": data.get("page", page),
            "total_pages": data.get("total_pages", 1),
        }

    return cache.get_or_set(
        _cache_key("search", query.lower(), page), fetch, SEARCH_CACHE_SECONDS
    )


BROWSE_CACHE_SECONDS = 60 * 60


def _title_page(data, page, media_type=None):
    """A page of TMDB results as {"results": [title dicts], "page", "total_pages"}.

    media_type is given for /discover results (which don't include it); /trending
    results carry their own and may include people, which are dropped.
    """
    results = []
    for result in data.get("results", []):
        kind = media_type or result.get("media_type")
        if kind in WATCHABLE_MEDIA_TYPES:
            results.append(_to_title(result, kind))
    return {
        "results": results,
        "page": data.get("page", page),
        "total_pages": data.get("total_pages", 1),
    }


def trending(page=1):
    """This week's trending movies and TV shows (Browse "All"). Cached about an hour."""

    def fetch():
        return _title_page(_get("/trending/all/week", {"page": page, "language": "en-US"}), page)

    return cache.get_or_set(_cache_key("trending", page), fetch, BROWSE_CACHE_SECONDS)


def discover(media_type, page=1):
    """Popular movies or TV shows (Browse "Movies" / "TV"). Cached about an hour."""

    def fetch():
        params = {"page": page, "sort_by": "popularity.desc", "include_adult": "false", "language": "en-US"}
        return _title_page(_get(f"/discover/{media_type}", params), page, media_type)

    return cache.get_or_set(_cache_key("discover", media_type, page), fetch, BROWSE_CACHE_SECONDS)


def discover_anime(media_type, page=1):
    """Popular Japanese animation, TV or movies (Browse "Anime"). Cached about an hour."""

    def fetch():
        params = {
            "page": page,
            "sort_by": "popularity.desc",
            "include_adult": "false",
            "language": "en-US",
            "with_genres": ANIMATION_GENRE_ID,
            "with_origin_country": "JP",
        }
        return _title_page(_get(f"/discover/{media_type}", params), page, media_type)

    return cache.get_or_set(_cache_key("anime", media_type, page), fetch, BROWSE_CACHE_SECONDS)


def _details(media_type, tmdb_id):
    """Movie or TV details in the simple title format, plus extra fields. Cached about 24 hours."""

    def fetch():
        data = _get(f"/{media_type}/{tmdb_id}", {"language": "en-US"})
        title = _to_title(data, media_type)
        title.update(
            {
                "release_date": data.get("release_date") or data.get("first_air_date") or "",
                "overview": data.get("overview") or "",
                "genres": [genre["name"] for genre in data.get("genres", [])],
                "runtime": data.get("runtime"),
                "number_of_seasons": data.get("number_of_seasons"),
            }
        )
        return title

    return cache.get_or_set(_cache_key("details", media_type, tmdb_id), fetch, DETAILS_CACHE_SECONDS)


def get_movie(tmdb_id):
    """Details for one movie. Raises TMDBUnavailable on failure."""
    return _details("movie", tmdb_id)


def get_tv(tmdb_id):
    """Details for one TV show. Raises TMDBUnavailable on failure."""
    return _details("tv", tmdb_id)


def get_configuration():
    """TMDB's image configuration (secure_base_url and sizes), cached for about 7 days."""

    def fetch():
        images = _get("/configuration")["images"]
        return {
            "secure_base_url": images["secure_base_url"],
            "poster_sizes": images.get("poster_sizes", []),
        }

    return cache.get_or_set(CONFIGURATION_CACHE_KEY, fetch, CONFIGURATION_CACHE_SECONDS)


def cached_configuration():
    """The image configuration if it's already cached, without contacting TMDB."""
    return cache.get(CONFIGURATION_CACHE_KEY)

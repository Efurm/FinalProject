from datetime import date, timedelta

from django.conf import settings
from django.utils import timezone

from . import tmdb
from .models import MediaItem


def _parse_date(value):
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None


def _stored_fields(details):
    """The MediaItem fields taken from a TMDB details dict."""
    return {
        "title": details["title"],
        "poster_path": details["poster_path"] or "",
        "release_date": _parse_date(details["release_date"]),
        "is_anime": details["is_anime"],
        "last_fetched_at": timezone.now(),
    }


def refresh_if_stale(item, details):
    """Update a stored title from fresh TMDB details if its copy is older than MEDIA_REFRESH_DAYS.

    Keeps stored data well inside TMDB's 6-month limit. A recent copy isn't touched.
    """
    if item.last_fetched_at >= timezone.now() - timedelta(days=settings.MEDIA_REFRESH_DAYS):
        return item
    for field, value in _stored_fields(details).items():
        setattr(item, field, value)
    item.save()
    return item


def get_or_create_media_item(media_type, tmdb_id):
    """Return the stored MediaItem, creating it from TMDB's details if it's new.

    A stored title never contacts TMDB, so pages using stored titles keep
    working during an outage. Title data comes only from TMDB on the server.
    Raises tmdb.TMDBUnavailable if the title is new and TMDB can't be reached.
    """
    existing = MediaItem.objects.filter(media_type=media_type, tmdb_id=tmdb_id).first()
    if existing:
        return existing

    details = tmdb.get_movie(tmdb_id) if media_type == "movie" else tmdb.get_tv(tmdb_id)
    # get_or_create, in case another request created the same title meanwhile.
    item, _ = MediaItem.objects.get_or_create(
        media_type=media_type,
        tmdb_id=tmdb_id,
        defaults=_stored_fields(details),
    )
    return item

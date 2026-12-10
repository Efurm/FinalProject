from django import template

from catalog import tmdb

register = template.Library()

# TMDB's documented image base URL, used until the configuration has been cached.
DEFAULT_IMAGE_BASE_URL = "https://image.tmdb.org/t/p/"

# A plain dark rectangle (2:3) shown when a title has no poster.
POSTER_PLACEHOLDER = (
    "data:image/svg+xml;utf8,"
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 2 3'>"
    "<rect width='2' height='3' fill='%231e2130'/></svg>"
)


@register.filter
def tmdb_image(poster_path, size="w185"):
    """Build a TMDB image URL: secure_base_url + size + path. {{ path|tmdb_image:"w185" }}

    Never contacts TMDB itself, so pages that use it keep working during an outage:
    it uses the cached configuration, or TMDB's documented base URL if none is cached.
    """
    if not poster_path:
        return POSTER_PLACEHOLDER
    configuration = tmdb.cached_configuration() or {}
    base_url = configuration.get("secure_base_url") or DEFAULT_IMAGE_BASE_URL
    return f"{base_url}{size}{poster_path}"

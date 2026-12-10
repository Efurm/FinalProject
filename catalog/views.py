from django.shortcuts import render
from django.views.decorators.vary import vary_on_headers

from tracking.models import WatchEntry

from . import services, tmdb
from .models import MediaItem

EMPTY_RESULTS = {"results": [], "page": 1, "total_pages": 1}


def _page_number(request):
    try:
        return max(1, int(request.GET.get("page", 1)))
    except ValueError:
        return 1


def _refresh_image_configuration():
    """Keep TMDB's image configuration cached for the tmdb_image filter.

    Optional: if it fails, the filter falls back to TMDB's documented image URL,
    so a configuration problem never hides search results.
    """
    try:
        tmdb.get_configuration()
    except tmdb.TMDBUnavailable:
        pass


def _with_statuses(user, results):
    """Add the user's status (or "") and rating to each result, using one database query."""
    tmdb_ids = [result["tmdb_id"] for result in results]
    entries = {
        (media_type, tmdb_id): (status, rating)
        for media_type, tmdb_id, status, rating in WatchEntry.objects.filter(
            user=user, media_item__tmdb_id__in=tmdb_ids
        ).values_list("media_item__media_type", "media_item__tmdb_id", "status", "rating")
    }
    with_statuses = []
    for result in results:
        status, rating = entries.get((result["media_type"], result["tmdb_id"]), ("", None))
        with_statuses.append({**result, "status": status, "rating": rating})
    return with_statuses


def _fetch_details(media_type, tmdb_id):
    return tmdb.get_movie(tmdb_id) if media_type == "movie" else tmdb.get_tv(tmdb_id)


def _stored_basics(item):
    """The stored copy of a title in the same shape as TMDB details (no overview or genres)."""
    return {
        "media_type": item.media_type,
        "tmdb_id": item.tmdb_id,
        "title": item.title,
        "year": item.year,
        "poster_path": item.poster_path,
        "is_anime": item.is_anime,
    }


def detail(request, media_type, tmdb_id):
    """A title's detail page (PRD story 22).

    If TMDB is down, a stored title shows its stored basics with a notice, and an
    unknown title shows a friendly message; the page never errors (stories 24-25).
    """
    tmdb_id = int(tmdb_id)
    stored = MediaItem.objects.filter(media_type=media_type, tmdb_id=tmdb_id).first()
    entry = (
        WatchEntry.objects.filter(user=request.user, media_item=stored).first() if stored else None
    )
    context = {
        "media_type": media_type,
        "tmdb_id": tmdb_id,
        "status": entry.status if entry else "",
        "rating": entry.rating if entry else None,
    }
    try:
        details = _fetch_details(media_type, tmdb_id)
    except tmdb.TMDBUnavailable:
        if stored is None:
            return render(request, "catalog/detail.html", {**context, "cannot_load": True})
        return render(
            request,
            "catalog/detail.html",
            {**context, "title": _stored_basics(stored), "details_unavailable": True},
        )
    if stored is not None:
        services.refresh_if_stale(stored, details)
    _refresh_image_configuration()
    return render(request, "catalog/detail.html", {**context, "title": details})


BROWSE_TAB_CHOICES = [("all", "All"), ("movie", "Movies"), ("tv", "TV"), ("anime", "Anime")]
ANIME_TYPE_CHOICES = [("tv", "TV"), ("movie", "Movies")]
BROWSE_TABS = [value for value, _ in BROWSE_TAB_CHOICES]
ANIME_TYPES = [value for value, _ in ANIME_TYPE_CHOICES]


def _browse_page(tab, anime_type, page):
    """Fetch the list for a Browse tab (PRD story 21)."""
    if tab == "movie" or tab == "tv":
        return tmdb.discover(tab, page)  # popular movies / TV shows
    if tab == "anime":
        return tmdb.discover_anime(anime_type, page)  # Japanese animation
    return tmdb.trending(page)  # "all": this week's trending titles


@vary_on_headers("HX-Request")
def browse(request):
    """Browse popular titles: All (trending), Movies, TV, and Anime (TV/Movies toggle).

    Tabs and paging are htmx requests that get only the browse content; the same
    URL renders the full page, so the address bar and back button work.
    """
    tab = request.GET.get("tab", "all")
    if tab not in BROWSE_TABS:
        tab = "all"
    anime_type = request.GET.get("type", "tv")
    if anime_type not in ANIME_TYPES:
        anime_type = "tv"

    unavailable = False
    data = EMPTY_RESULTS
    try:
        data = _browse_page(tab, anime_type, _page_number(request))
    except tmdb.TMDBUnavailable:
        unavailable = True
    else:
        _refresh_image_configuration()
        data = {**data, "results": _with_statuses(request.user, data["results"])}

    context = {
        "tab": tab,
        "anime_type": anime_type,
        "unavailable": unavailable,
        "tab_choices": BROWSE_TAB_CHOICES,
        "anime_choices": ANIME_TYPE_CHOICES,
        **data,
    }
    template = "catalog/browse.html#browse_content" if request.htmx else "catalog/browse.html"
    return render(request, template, context)


@vary_on_headers("HX-Request")
def search(request):
    """One view for both search modes (PRD stories 16-18).

    htmx requests (typing in the top bar) get only the dropdown fragment;
    normal requests (Enter, refresh, bookmark) get the full results page.
    If TMDB fails, both show a friendly message (story 23).
    """
    query = request.GET.get("q", "").strip()
    unavailable = False
    data = EMPTY_RESULTS
    if query:
        try:
            data = tmdb.search(query, _page_number(request))
        except tmdb.TMDBUnavailable:
            unavailable = True
        else:
            _refresh_image_configuration()
            data = {**data, "results": _with_statuses(request.user, data["results"])}

    template = "catalog/search.html#dropdown" if request.htmx else "catalog/search.html"
    return render(request, template, {"query": query, "unavailable": unavailable, **data})

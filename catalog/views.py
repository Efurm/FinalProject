from django.shortcuts import render
from django.views.decorators.vary import vary_on_headers

from tracking.models import WatchEntry

from . import tmdb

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

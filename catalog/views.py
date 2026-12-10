from django.shortcuts import render
from django.views.decorators.vary import vary_on_headers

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

    template = "catalog/search.html#dropdown" if request.htmx else "catalog/search.html"
    return render(request, template, {"query": query, "unavailable": unavailable, **data})

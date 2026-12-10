from django.db.models import Count
from django.http import HttpResponseBadRequest
from django.shortcuts import render
from django.views.decorators.http import require_POST
from django.views.decorators.vary import vary_on_headers

from catalog import tmdb
from catalog.services import get_or_create_media_item

from .models import WatchEntry

STATUSES = WatchEntry.Status


def status_counts(user):
    """[(status, count), ...] for every status in display order, including zeros."""
    counts = dict(
        WatchEntry.objects.filter(user=user).values_list("status").annotate(n=Count("id"))
    )
    return [(status, counts.get(status.value, 0)) for status in STATUSES]


@vary_on_headers("HX-Request")
def my_titles(request):
    """All of the user's tracked titles, one status tab at a time (PRD story 34)."""
    tab = request.GET.get("status", STATUSES.WATCHING)
    if tab not in STATUSES.values:
        tab = STATUSES.WATCHING
    entries = (
        WatchEntry.objects.filter(user=request.user, status=tab)
        .select_related("media_item")
        .order_by("-updated_at")
    )
    context = {"tab": tab, "entries": entries, "counts": status_counts(request.user)}
    template = "tracking/my_titles.html#tab_content" if request.htmx else "tracking/my_titles.html"
    return render(request, template, context)


def _row_removed_response(request, tab):
    """Send no row (htmx removes the targeted row) plus updated tab counts out-of-band."""
    return render(
        request,
        "tracking/my_titles.html#tabs",
        {"tab": tab, "counts": status_counts(request.user), "oob": True},
    )


def _pill_response(request, media_type, tmdb_id, status):
    return render(
        request,
        "core/partials/status_pill.html",
        {"media_type": media_type, "tmdb_id": tmdb_id, "status": status},
    )


@require_POST
def set_status(request, media_type, tmdb_id):
    """Set the user's status for a title with one click (PRD stories 26, 27, 35)."""
    status = request.POST.get("status")
    if status not in STATUSES.values:
        return HttpResponseBadRequest("Invalid status.")

    try:
        media_item = get_or_create_media_item(media_type, int(tmdb_id))
    except tmdb.TMDBUnavailable:
        # Only possible for a title that isn't stored yet. Nothing is created.
        return render(request, "core/partials/status_error.html")

    # One entry per user per title: create it on the first click, update it after that.
    entry, _ = WatchEntry.objects.update_or_create(
        user=request.user, media_item=media_item, defaults={"status": status}
    )

    if request.POST.get("context") == "my_titles":
        # On My Titles the menu targets the whole row.
        tab = request.POST.get("tab")
        if entry.status != tab:
            return _row_removed_response(request, tab)
        return render(request, "tracking/my_titles.html#row", {"entry": entry, "tab": tab})

    return _pill_response(request, media_type, tmdb_id, entry.status)


@require_POST
def untrack(request, media_type, tmdb_id):
    """Stop tracking a title: delete the user's entry (PRD story 28). Lists aren't affected."""
    WatchEntry.objects.filter(
        user=request.user, media_item__media_type=media_type, media_item__tmdb_id=tmdb_id
    ).delete()

    if request.POST.get("context") == "my_titles":
        return _row_removed_response(request, request.POST.get("tab"))
    return _pill_response(request, media_type, tmdb_id, "")

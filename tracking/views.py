from django.db.models import Count
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST
from django.views.decorators.vary import vary_on_headers

from catalog import tmdb
from catalog.services import get_or_create_media_item

from . import services
from .models import WatchEntry

STATUSES = WatchEntry.Status
RATEABLE_STATUSES = (STATUSES.COMPLETED, STATUSES.DROPPED)
VALID_RATINGS = {str(n) for n in range(1, 11)}


def status_counts(user):
    """[(status, count), ...] for every status in display order, including zeros."""
    counts = dict(
        WatchEntry.objects.filter(user=user).values_list("status").annotate(n=Count("id"))
    )
    return [(status, counts.get(status.value, 0)) for status in STATUSES]


def my_titles_context(user, tab, embedded=False):
    """Context for the My Titles tabs and table (also used by the dashboard's My titles card)."""
    if tab not in STATUSES.values:
        tab = STATUSES.WATCHING
    entries = (
        WatchEntry.objects.filter(user=user, status=tab)
        .select_related("media_item")
        .order_by("-updated_at")
    )
    return {"tab": tab, "entries": entries, "counts": status_counts(user), "embedded": embedded}


@vary_on_headers("HX-Request")
def my_titles(request):
    """All of the user's tracked titles, one status tab at a time (PRD story 34).

    ?embed=1 marks requests from the dashboard card, whose tabs don't change the address bar.
    """
    context = my_titles_context(
        request.user, request.GET.get("status", STATUSES.WATCHING), request.GET.get("embed") == "1"
    )
    template = "tracking/my_titles.html#tab_content" if request.htmx else "tracking/my_titles.html"
    return render(request, template, context)


def _row_removed_response(request, tab):
    """Send no row (htmx removes the targeted row) plus updated tab counts out-of-band."""
    return render(
        request,
        "tracking/my_titles.html#tabs",
        {
            "tab": tab,
            "counts": status_counts(request.user),
            "oob": True,
            "embedded": request.POST.get("embedded") == "1",
        },
    )


def _pill_response(request, media_type, tmdb_id, entry=None, open_rating=False):
    return render(
        request,
        "core/partials/status_pill.html",
        {
            "media_type": media_type,
            "tmdb_id": tmdb_id,
            "status": entry.status if entry else "",
            "rating": entry.rating if entry else None,
            "open_rating": open_rating,
        },
    )


@require_POST
def set_status(request, media_type, tmdb_id):
    """Set the user's status for a title with one click (PRD stories 26, 27, 35).

    Marking an unrated title Completed opens the rating picker (story 30).
    """
    status = request.POST.get("status")
    if status not in STATUSES.values:
        return HttpResponseBadRequest("Invalid status.")

    try:
        media_item = get_or_create_media_item(media_type, int(tmdb_id))
    except tmdb.TMDBUnavailable:
        # Only possible for a title that isn't stored yet. Nothing is created.
        return render(request, "core/partials/status_error.html")

    previous_status = (
        WatchEntry.objects.filter(user=request.user, media_item=media_item)
        .values_list("status", flat=True)
        .first()
    )
    entry = services.set_status(request.user, media_item, status)
    just_completed = status == STATUSES.COMPLETED and previous_status != STATUSES.COMPLETED
    open_rating = just_completed and entry.rating is None

    if request.POST.get("context") == "my_titles":
        # On My Titles the menu targets the whole row.
        tab = request.POST.get("tab")
        if entry.status != tab:
            return _row_removed_response(request, tab)
        return render(
            request,
            "tracking/my_titles.html#row",
            {"entry": entry, "tab": tab, "embedded": request.POST.get("embedded") == "1"},
        )

    return _pill_response(request, media_type, tmdb_id, entry, open_rating)


@require_POST
def set_rating(request, media_type, tmdb_id):
    """Rate a completed or dropped title 1-10, or clear the rating (PRD story 29).

    Planned and Watching titles can't be rated (400). Only the rating is saved,
    so completed_at and the "Recently completed" order never change.
    """
    entry = get_object_or_404(
        WatchEntry, user=request.user, media_item__media_type=media_type, media_item__tmdb_id=tmdb_id
    )
    if entry.status not in RATEABLE_STATUSES:
        return HttpResponseBadRequest("Only completed or dropped titles can be rated.")
    value = request.POST.get("rating", "")
    if value and value not in VALID_RATINGS:
        return HttpResponseBadRequest("Rating must be a whole number from 1 to 10.")
    entry.rating = int(value) if value else None
    entry.save(update_fields=["rating"])
    return render(
        request,
        "core/partials/rating_badge.html",
        {"media_type": media_type, "tmdb_id": tmdb_id, "rating": entry.rating},
    )


@require_POST
def untrack(request, media_type, tmdb_id):
    """Stop tracking a title: delete the user's entry (PRD story 28). Lists aren't affected."""
    WatchEntry.objects.filter(
        user=request.user, media_item__media_type=media_type, media_item__tmdb_id=tmdb_id
    ).delete()

    if request.POST.get("context") == "my_titles":
        return _row_removed_response(request, request.POST.get("tab"))
    return _pill_response(request, media_type, tmdb_id)

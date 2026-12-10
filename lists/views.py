from django.db import IntegrityError, transaction
from django.db.models import Count
from django.http import HttpResponseBadRequest, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST
from django_htmx.http import HttpResponseClientRedirect

from catalog import tmdb
from catalog.services import get_or_create_media_item
from core.permissions import can_edit_list, can_manage_list, editable_lists_for, visible_lists_for
from tracking.models import WatchEntry

from .forms import WatchListForm
from .models import ListItem, ListMembership, WatchList

MEDIA_TYPES = ("movie", "tv")


def _visible_list(request, pk):
    """The list if the user may see it; otherwise 404 (it looks like it doesn't exist)."""
    return get_object_or_404(visible_lists_for(request.user), pk=pk)


def index(request):
    """Your lists, each with its item count (PRD story 47)."""
    lists = visible_lists_for(request.user).annotate(item_count=Count("items")).order_by("name")
    return render(request, "lists/index.html", {"lists": lists})


def create(request):
    """Create a new list; its creator becomes the owner (PRD story 47)."""
    form = WatchListForm(request.POST or None, owner=request.user)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():  # the list and its owner membership are created together
            watchlist = form.save(commit=False)
            watchlist.owner = request.user
            watchlist.save()
            ListMembership.objects.create(
                watchlist=watchlist, user=request.user, role=ListMembership.Role.OWNER
            )
        return redirect("lists:detail", pk=watchlist.pk)
    return render(request, "lists/form.html", {"form": form})


def detail(request, pk):
    """A list's titles, with who added each and your own status."""
    watchlist = _visible_list(request, pk)
    items = list(watchlist.items.select_related("media_item", "added_by").order_by("-added_at"))
    entries = {
        entry.media_item_id: entry
        for entry in WatchEntry.objects.filter(
            user=request.user, media_item__in=[item.media_item_id for item in items]
        )
    }
    for item in items:
        item.my_entry = entries.get(item.media_item_id)
    context = {
        "watchlist": watchlist,
        "items": items,
        "item_count": len(items),
        "can_edit": can_edit_list(request.user, watchlist),
        "can_manage": can_manage_list(request.user, watchlist),
    }
    return render(request, "lists/detail.html", context)


def edit(request, pk):
    """Rename a list (owner only, PRD story 52)."""
    watchlist = _visible_list(request, pk)
    if not can_manage_list(request.user, watchlist):
        return HttpResponseForbidden("Only the owner can rename this list.")
    form = WatchListForm(request.POST or None, instance=watchlist, owner=watchlist.owner)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("lists:detail", pk=watchlist.pk)
    return render(request, "lists/form.html", {"form": form, "watchlist": watchlist})


@require_POST
def delete(request, pk):
    """Delete a list (owner only, PRD story 52), then go back to the Lists page."""
    watchlist = _visible_list(request, pk)
    if not can_manage_list(request.user, watchlist):
        return HttpResponseForbidden("Only the owner can delete this list.")
    watchlist.delete()
    if request.htmx:
        return HttpResponseClientRedirect(reverse("lists:index"))
    return redirect("lists:index")


def add_menu(request, media_type, tmdb_id):
    """The "+ List" menu: the lists you can add this title to (loaded when the menu opens)."""
    lists = editable_lists_for(request.user).order_by("name")
    return render(
        request, "lists/add_menu.html", {"lists": lists, "media_type": media_type, "tmdb_id": tmdb_id}
    )


def _result(request, message):
    return render(request, "lists/add_menu.html#result", {"message": message})


@require_POST
def add_item(request, pk):
    """Add a title to a list from the "+ List" menu (PRD stories 54, 59)."""
    watchlist = get_object_or_404(editable_lists_for(request.user), pk=pk)
    media_type, tmdb_id = request.POST.get("media_type"), request.POST.get("tmdb_id", "")
    if media_type not in MEDIA_TYPES or not tmdb_id.isdigit():
        return HttpResponseBadRequest("Invalid title.")
    try:
        media_item = get_or_create_media_item(media_type, int(tmdb_id))
    except tmdb.TMDBUnavailable:
        return _result(request, "Couldn't add this title right now.")
    if ListItem.objects.filter(watchlist=watchlist, media_item=media_item).exists():
        return _result(request, "Already on this list")
    try:
        with transaction.atomic():
            ListItem.objects.create(watchlist=watchlist, media_item=media_item, added_by=request.user)
    except IntegrityError:  # someone added the same title at the same moment
        return _result(request, "Already on this list")
    count = watchlist.items.count()
    return _result(request, f"Added to {watchlist.name} ({count} title{'s' if count != 1 else ''})")


@require_POST
def remove_item(request, pk, item_pk):
    """Remove a title from a list (PRD story 55). The row disappears and the count updates."""
    watchlist = _visible_list(request, pk)
    if not can_edit_list(request.user, watchlist):
        return HttpResponseForbidden("You can't edit this list.")
    get_object_or_404(ListItem, pk=item_pk, watchlist=watchlist).delete()
    return render(
        request, "lists/detail.html#count", {"item_count": watchlist.items.count(), "oob": True}
    )

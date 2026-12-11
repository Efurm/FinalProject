import re

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.db.models import Count
from django.http import HttpResponseBadRequest, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.views.decorators.vary import vary_on_headers
from django_htmx.http import HttpResponseClientRedirect

from catalog import tmdb
from catalog.services import get_or_create_media_item
from friends.selectors import are_friends, friends_of
from core.permissions import can_edit_list, can_manage_list, editable_lists_for, visible_lists_for
from tracking.models import WatchEntry

from .forms import WatchListForm
from .models import ListItem, ListMembership, WatchList

MEDIA_TYPES = ("movie", "tv")
User = get_user_model()
MEMBER_ROLES = (ListMembership.Role.EDITOR, ListMembership.Role.VIEWER)
MEMBER_ROLE_CHOICES = [(ListMembership.Role.EDITOR, "Editor"), (ListMembership.Role.VIEWER, "Viewer")]


def _visible_list(request, pk):
    """The list if the user may see it; otherwise 404 (it looks like it doesn't exist)."""
    return get_object_or_404(visible_lists_for(request.user), pk=pk)


def index(request):
    """My lists, and lists shared with me (PRD stories 47 and 50)."""
    memberships = ListMembership.objects.filter(user=request.user).select_related(
        "watchlist", "watchlist__owner"
    ).annotate(
        item_count=Count("watchlist__items")
    ).order_by("watchlist__name")
    mine = [m for m in memberships if m.role == ListMembership.Role.OWNER]
    shared = [m for m in memberships if m.role != ListMembership.Role.OWNER]
    return render(request, "lists/index.html", {"mine": mine, "shared": shared})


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


def _items_with_my_entries(user, watchlist):
    """The list's items, newest first, each with the viewer's own WatchEntry (or None)."""
    items = list(watchlist.items.select_related("media_item", "added_by").order_by("-added_at"))
    entries = {
        entry.media_item_id: entry
        for entry in WatchEntry.objects.filter(user=user, media_item__in=[i.media_item_id for i in items])
    }
    for item in items:
        item.my_entry = entries.get(item.media_item_id)
    return items


def _members_context(watchlist):
    """Members and the owner's friends who could still be added (PRD story 50)."""
    memberships = list(watchlist.memberships.select_related("user").order_by("user__username"))
    member_ids = {m.user_id for m in memberships}
    addable = [f for f in friends_of(watchlist.owner) if f.pk not in member_ids]
    return {"memberships": memberships, "addable_friends": addable, "member_roles": MEMBER_ROLE_CHOICES}


@vary_on_headers("HX-Request")
def detail(request, pk):
    """A list's titles, notes and who added each; members and settings for the owner.

    htmx requests (the dashboard card expanding) get a compact preview of the items.
    """
    watchlist = _visible_list(request, pk)
    items = _items_with_my_entries(request.user, watchlist)
    if request.htmx:
        return render(request, "lists/detail.html#preview", {"watchlist": watchlist, "items": items})
    can_manage = can_manage_list(request.user, watchlist)
    context = {
        "watchlist": watchlist,
        "items": items,
        "item_count": len(items),
        "can_edit": can_edit_list(request.user, watchlist),
        "can_manage": can_manage,
        "is_member": watchlist.memberships.filter(user=request.user).exists(),
        "visibility_choices": WatchList.Visibility.choices,
    }
    if can_manage:
        context.update(_members_context(watchlist))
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
    watchlist = _visible_list(request, pk)
    if not can_edit_list(request.user, watchlist):
        return HttpResponseForbidden("You can't edit this list.")
    media_type, tmdb_id = request.POST.get("media_type"), request.POST.get("tmdb_id", "")
    if media_type not in MEDIA_TYPES or not re.fullmatch(tmdb.TMDB_ID_PATTERN, tmdb_id):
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


@require_POST
def add_member(request, pk):
    """Add a member to a list (owner only)."""
    watchlist = _visible_list(request, pk)
    if not can_manage_list(request.user, watchlist):
        return HttpResponseForbidden("Only the owner can manage members.")
    role = request.POST.get("role")
    if role not in MEMBER_ROLES:
        return HttpResponseBadRequest("Role must be editor or viewer.")
    user_id = request.POST.get("user", "")
    member = User.objects.filter(pk=user_id).first() if user_id.isdecimal() else None
    if member is None or not are_friends(request.user, member):
        # Only friends can be added (PRD story 50); checked here, not just in the form.
        return HttpResponseBadRequest("You can only add your friends.")
    if ListMembership.objects.filter(watchlist=watchlist, user=member).exists():
        return _members_response(request, watchlist, f"{member.username} is already a member")
    try:
        with transaction.atomic():
            ListMembership.objects.create(watchlist=watchlist, user=member, role=role)
    except IntegrityError:  # added at the same moment by another request
        return _members_response(request, watchlist, f"{member.username} is already a member")
    return _members_response(request, watchlist, f"Added {member.username} as {role}")


def _members_response(request, watchlist, message=""):
    context = {"watchlist": watchlist, "members_message": message, **_members_context(watchlist)}
    return render(request, "lists/detail.html#members", context)


@require_POST
def edit_note(request, pk, item_pk):
    """Add or change the note on a list item."""
    watchlist = _visible_list(request, pk)
    if not can_edit_list(request.user, watchlist):
        return HttpResponseForbidden("You can't edit this list.")
    item = get_object_or_404(ListItem, pk=item_pk, watchlist=watchlist)
    item.note = request.POST.get("note", "")[:200]
    item.save(update_fields=["note"])
    item.my_entry = WatchEntry.objects.filter(user=request.user, media_item=item.media_item).first()
    return render(
        request, "lists/detail.html#item_row", {"watchlist": watchlist, "item": item, "can_edit": True}
    )



def _managed_list(request, pk):
    """The list if the user may see it (else 404) and manage it (else None)."""
    watchlist = _visible_list(request, pk)
    return watchlist if can_manage_list(request.user, watchlist) else None


@require_POST
def change_role(request, pk, user_pk):
    """Switch a member between editor and viewer (owner only, PRD story 51)."""
    watchlist = _managed_list(request, pk)
    if watchlist is None:
        return HttpResponseForbidden("Only the owner can manage members.")
    role = request.POST.get("role")
    if role not in MEMBER_ROLES:
        return HttpResponseBadRequest("Role must be editor or viewer.")
    membership = get_object_or_404(
        ListMembership.objects.exclude(role=ListMembership.Role.OWNER), watchlist=watchlist, user_id=user_pk
    )
    membership.role = role
    membership.save(update_fields=["role"])
    return _members_response(request, watchlist, f"{membership.user.username} is now {role}")


@require_POST
def remove_member(request, pk, user_pk):
    """Remove a member (owner only, PRD story 51). The owner can't be removed."""
    watchlist = _managed_list(request, pk)
    if watchlist is None:
        return HttpResponseForbidden("Only the owner can manage members.")
    membership = get_object_or_404(
        ListMembership.objects.exclude(role=ListMembership.Role.OWNER), watchlist=watchlist, user_id=user_pk
    )
    name = membership.user.username
    membership.delete()
    return _members_response(request, watchlist, f"Removed {name}")


@require_POST
def leave(request, pk):
    """Leave a list you're a member of (PRD story 53). The owner can't leave; they can delete it."""
    watchlist = _visible_list(request, pk)
    membership = get_object_or_404(ListMembership, watchlist=watchlist, user=request.user)
    if membership.role == ListMembership.Role.OWNER:
        return HttpResponseBadRequest("The owner can't leave a list. Delete it instead.")
    membership.delete()
    if request.htmx:
        return HttpResponseClientRedirect(reverse("lists:index"))
    return redirect("lists:index")


@require_POST
def visibility(request, pk):
    """Set who can see the list: private, friends or public (owner only, PRD story 49)."""
    watchlist = _managed_list(request, pk)
    if watchlist is None:
        return HttpResponseForbidden("Only the owner can change visibility.")
    value = request.POST.get("visibility")
    if value not in WatchList.Visibility.values:
        return HttpResponseBadRequest("Invalid visibility.")
    watchlist.visibility = value
    watchlist.save(update_fields=["visibility"])
    return render(
        request,
        "lists/detail.html#visibility",
        {"watchlist": watchlist, "visibility_choices": WatchList.Visibility.choices, "visibility_saved": True},
    )

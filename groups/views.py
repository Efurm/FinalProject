from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.http import HttpResponse, HttpResponseBadRequest, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.views.decorators.http import require_POST
from django_htmx.http import HttpResponseClientRedirect

from core.permissions import is_group_admin
from friends.selectors import are_friends, friends_of
from lists.models import WatchList

from .forms import WatchGroupForm
from .grid import build_grid
from .models import GroupInvite, GroupMembership, WatchGroup

User = get_user_model()

SHARING_NOTICE = "Group members can see your status for titles on the shared list."


def full_message():
    return f"This group is full ({settings.GROUP_MAX_MEMBERS} members)"


def _is_full(group, count_pending):
    """At most GROUP_MAX_MEMBERS members, admin included (PRD story 67).

    When inviting, pending invites count too, so a group can't be over-invited;
    when accepting, only actual members count.
    """
    taken = group.memberships.count()
    if count_pending:
        taken += group.invites.filter(status=GroupInvite.Status.PENDING).count()
    return taken >= settings.GROUP_MAX_MEMBERS


def pending_invites(user):
    return (
        GroupInvite.objects.filter(invited_user=user, status=GroupInvite.Status.PENDING)
        .select_related("group", "invited_by")
        .order_by("-created_at")
    )


def _page_context(user, message=""):
    """Pending invites, then your groups; admins also get the friends they could invite."""
    memberships = (
        GroupMembership.objects.filter(user=user).select_related("group").order_by("group__name")
    )
    cards = []
    for membership in memberships:
        group = membership.group
        # "admin" sorts before "member", so the admin comes first.
        members = list(group.memberships.select_related("user").order_by("role", "user__username"))
        card = {"group": group, "role": membership.role, "members": members}
        if membership.role == GroupMembership.Role.ADMIN:
            taken = {m.user_id for m in members} | set(
                group.invites.filter(status=GroupInvite.Status.PENDING).values_list("invited_user", flat=True)
            )
            card["invitable"] = [f for f in friends_of(user) if f.pk not in taken]
        cards.append(card)
    invites = pending_invites(user)
    return {
        "message": message,
        "invites": invites,
        "group_invite_count": invites.count(),
        "cards": cards,
        "sharing_notice": SHARING_NOTICE,
    }


def _content_response(request, message):
    """The Groups page content after an action, plus the sidebar badge out-of-band.

    From the dashboard (context=dashboard), answer with the Watch groups card instead.
    """
    if request.POST.get("context") == "dashboard":
        from core.dashboard import groups_card_context

        card = render_to_string(
            "core/partials/groups_card.html", {**groups_card_context(request.user), "message": message}, request
        )
        badge = render_to_string(
            "groups/index.html#badge",
            {"group_invite_count": pending_invites(request.user).count(), "oob_badge": True},
            request,
        )
        return HttpResponse(card + badge)
    context = {**_page_context(request.user, message), "oob_badge": True}
    return render(request, "groups/index.html#groups_content", context)


def index(request):
    """Your invites and watch groups (PRD stories 62-69)."""
    return render(request, "groups/index.html", _page_context(request.user))


def create(request):
    """Create a watch group; its creator becomes its only admin."""
    form = WatchGroupForm(request.POST or None, creator=request.user)
    if request.method == "POST" and form.is_valid():
        # The group, its admin and its shared list are created together (PRD stories 62, 64, 70).
        with transaction.atomic():
            group = form.save(commit=False)
            group.created_by = request.user
            group.save()
            GroupMembership.objects.create(group=group, user=request.user, role=GroupMembership.Role.ADMIN)
            # No ListMembership rows: members reach the shared list through the group,
            # so it never appears on anyone's Lists page.
            WatchList.objects.create(
                owner=request.user, name=group.name, visibility=WatchList.Visibility.PRIVATE, group=group
            )
        return redirect("groups:index")
    return render(request, "groups/form.html", {"form": form})


@require_POST
def invite(request, pk):
    """Invite a friend to a group (admin only, PRD stories 65-67)."""
    group = get_object_or_404(WatchGroup, pk=pk, memberships__user=request.user)  # outsiders: 404
    if not is_group_admin(request.user, group):
        return HttpResponseForbidden("Only the admin can invite.")
    user_id = request.POST.get("user", "")
    friend = User.objects.filter(pk=user_id).first() if user_id.isdecimal() else None
    if friend is None or not are_friends(request.user, friend):
        return HttpResponseBadRequest("You can only invite your friends.")
    if group.memberships.filter(user=friend).exists():
        return _content_response(request, f"{friend.username} is already a member")
    if group.invites.filter(invited_user=friend, status=GroupInvite.Status.PENDING).exists():
        return _content_response(request, "Invite already pending")
    if _is_full(group, count_pending=True):
        return _content_response(request, full_message())
    try:
        with transaction.atomic():
            GroupInvite.objects.create(group=group, invited_user=friend, invited_by=request.user)
    except IntegrityError:  # invited at the same moment by another request
        return _content_response(request, "Invite already pending")
    return _content_response(request, f"Invited {friend.username} to {group.name}")


def _my_pending_invite(request, pk):
    """One of the user's own pending invites; anything else is a 404."""
    return get_object_or_404(
        GroupInvite.objects.select_related("group"), pk=pk, invited_user=request.user,
        status=GroupInvite.Status.PENDING,
    )


@require_POST
def accept_invite(request, pk):
    """Join a group you were invited to (PRD story 69)."""
    invite = _my_pending_invite(request, pk)
    if _is_full(invite.group, count_pending=False):  # re-checked: the group may have filled up since
        return _content_response(request, full_message())
    with transaction.atomic():
        GroupMembership.objects.create(group=invite.group, user=request.user, role=GroupMembership.Role.MEMBER)
        invite.status = GroupInvite.Status.ACCEPTED
        invite.save(update_fields=["status"])
    return _content_response(request, f"You joined {invite.group.name}")


@require_POST
def decline_invite(request, pk):
    """Decline an invite (PRD story 69). It's kept as declined; the admin can invite again later."""
    invite = _my_pending_invite(request, pk)
    invite.status = GroupInvite.Status.DECLINED
    invite.save(update_fields=["status"])
    return _content_response(request, f"Declined the invite to {invite.group.name}")


def _my_group(request, pk):
    """A group the user belongs to; anyone else gets a 404."""
    return get_object_or_404(WatchGroup, pk=pk, memberships__user=request.user)


@require_POST
def leave(request, pk):
    """Leave a group (PRD story 74). The admin can't leave; they delete the group instead (story 76)."""
    group = _my_group(request, pk)
    if is_group_admin(request.user, group):
        return HttpResponseBadRequest("The admin can't leave the group. Delete it instead.")
    group.memberships.filter(user=request.user).delete()
    if request.htmx:
        return HttpResponseClientRedirect(reverse("groups:index"))
    return redirect("groups:index")


@require_POST
def remove_member(request, pk, user_pk):
    """Remove a member (admin only, PRD story 75). The admin can't remove themselves."""
    group = _my_group(request, pk)
    if not is_group_admin(request.user, group):
        return HttpResponseForbidden("Only the admin can remove members.")
    if user_pk == request.user.pk:
        return HttpResponseBadRequest("The admin can't remove themselves. Delete the group instead.")
    membership = get_object_or_404(GroupMembership, group=group, user_id=user_pk)
    name = membership.user.username
    membership.delete()
    return render(request, "groups/detail.html#members", _detail_context(request, group, f"Removed {name}"))


@require_POST
def delete(request, pk):
    """Delete a group (admin only, PRD story 76).

    Its shared list (WatchList.group, CASCADE) and that list's items, the memberships and the
    invites all go with it. Stored titles (MediaItem) are shared, so they stay.
    """
    group = _my_group(request, pk)
    if not is_group_admin(request.user, group):
        return HttpResponseForbidden("Only the admin can delete the group.")
    group.delete()
    if request.htmx:
        return HttpResponseClientRedirect(reverse("groups:index"))
    return redirect("groups:index")


def _detail_context(request, group, message=""):
    from lists.views import _items_with_my_entries

    shared = group.shared_list
    items = _items_with_my_entries(request.user, shared)
    return {
        "group": group,
        "watchlist": shared,
        "items": items,
        "item_count": len(items),
        "can_edit": True,  # every member edits the shared list (PRD story 70)
        "is_admin": is_group_admin(request.user, group),
        "members": group.memberships.select_related("user").order_by("role", "user__username"),
        "grid": build_grid(group, request.user),
        "members_message": message,
    }


def detail(request, pk):
    """The group page: members, the shared list and who has watched what (PRD stories 70-76)."""
    group = _my_group(request, pk)
    return render(request, "groups/detail.html", _detail_context(request, group))


def grid(request, pk):
    """The member grid on its own (the dashboard card expands to this)."""
    group = _my_group(request, pk)
    return render(request, "groups/detail.html#grid", {"group": group, "grid": build_grid(group, request.user)})

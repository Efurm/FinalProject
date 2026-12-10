from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.http import HttpResponseBadRequest, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.permissions import is_group_admin
from friends.selectors import are_friends, friends_of
from lists.models import WatchList

from .forms import WatchGroupForm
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
    """The Groups page content after an action, plus the sidebar badge out-of-band."""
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
    friend = User.objects.filter(pk=request.POST.get("user")).first()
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

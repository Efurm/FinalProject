"""Read-only friend queries used across the app (profiles, lists and groups use these later)."""

from django.contrib.auth import get_user_model
from django.db.models import Q

from .models import FriendRequest

User = get_user_model()


def friends_of(user):
    """Users with an accepted request to or from `user`, in either direction."""
    accepted = FriendRequest.objects.filter(status=FriendRequest.Status.ACCEPTED)
    return User.objects.filter(
        Q(pk__in=accepted.filter(from_user=user).values("to_user"))
        | Q(pk__in=accepted.filter(to_user=user).values("from_user"))
    ).order_by("username")


def are_friends(a, b):
    return FriendRequest.objects.filter(
        Q(from_user=a, to_user=b) | Q(from_user=b, to_user=a),
        status=FriendRequest.Status.ACCEPTED,
    ).exists()


def incoming_requests(user):
    """Pending requests sent to `user`, newest first."""
    return (
        FriendRequest.objects.filter(to_user=user, status=FriendRequest.Status.PENDING)
        .select_related("from_user")
        .order_by("-created_at")
    )


def outgoing_requests(user):
    """Pending requests `user` has sent, newest first."""
    return (
        FriendRequest.objects.filter(from_user=user, status=FriendRequest.Status.PENDING)
        .select_related("to_user")
        .order_by("-created_at")
    )


def titles_in_common(a, b):
    """Titles both users have marked Completed (PRD story 44), alphabetically.

    Each .filter() is a separate join, so each user needs their own Completed entry.
    """
    from catalog.models import MediaItem

    completed = "completed"
    return (
        MediaItem.objects.filter(watch_entries__user=a, watch_entries__status=completed)
        .filter(watch_entries__user=b, watch_entries__status=completed)
        .order_by("title")
    )


def relationship(viewer, other):
    """How `viewer` relates to `other`: ("self"|"friends"|"pending_out"|"pending_in"|"none", request)."""
    if viewer == other:
        return "self", None
    row = FriendRequest.objects.filter(
        Q(from_user=viewer, to_user=other) | Q(from_user=other, to_user=viewer)
    ).first()
    if row is None:
        return "none", None
    if row.status == FriendRequest.Status.ACCEPTED:
        return "friends", row
    return ("pending_out" if row.from_user == viewer else "pending_in"), row

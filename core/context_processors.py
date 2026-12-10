from friends.models import FriendRequest
from groups.models import GroupInvite


def nav_counts(request):
    """Counts for the sidebar badges on every page: friend requests and group invites."""
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return {}
    return {
        "friend_request_count": FriendRequest.objects.filter(
            to_user=user, status=FriendRequest.Status.PENDING
        ).count(),
        "group_invite_count": GroupInvite.objects.filter(
            invited_user=user, status=GroupInvite.Status.PENDING
        ).count(),
    }

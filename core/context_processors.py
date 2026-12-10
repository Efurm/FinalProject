from friends.models import FriendRequest


def nav_counts(request):
    """Counts for the sidebar badges on every page (Friends now; Groups invites in Phase 10)."""
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return {}
    return {
        "friend_request_count": FriendRequest.objects.filter(
            to_user=user, status=FriendRequest.Status.PENDING
        ).count()
    }

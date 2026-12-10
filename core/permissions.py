"""Object-level and privacy checks, as plain functions (see CLAUDE.md, "Authentication and authorization")."""

from friends.selectors import are_friends


def can_see_activity(viewer, owner):
    """Can `viewer` see `owner`'s tracked titles and ratings? (PRD stories 9-10)

    Always for yourself; for friends only when the owner's setting is "Friends";
    never for anyone else. (Watch groups have their own shared-list exception, Phase 11.)
    """
    if viewer == owner:
        return True
    if owner.activity_visibility != owner.ActivityVisibility.FRIENDS:
        return False
    return are_friends(viewer, owner)


# --- Watch lists (Phase 8: owner only; Phase 9 adds editors, viewers and visibility) ---

def visible_lists_for(user):
    """Lists `user` may open. Views filter with this so anything else is a 404."""
    from lists.models import WatchList

    return WatchList.objects.filter(owner=user)


def editable_lists_for(user):
    """Lists `user` may add titles to (shown in the "+ List" menu)."""
    from lists.models import WatchList

    return WatchList.objects.filter(owner=user)


def can_view_list(user, watchlist):
    return watchlist.owner_id == user.id


def can_edit_list(user, watchlist):
    """Add and remove titles."""
    return watchlist.owner_id == user.id


def can_manage_list(user, watchlist):
    """Rename and delete (and, from Phase 9, manage members)."""
    return watchlist.owner_id == user.id

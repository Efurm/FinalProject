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


# --- Watch lists (PRD stories 49-61) ---
# Roles live in ListMembership (owner/editor/viewer). Visibility: private = members only;
# friends = members plus the owner's friends; public = anyone logged in.
# Members keep access even after an unfriend.

def _role(user, watchlist):
    """The user's role on the list, or None if they aren't a member.

    Members of a list's watch group count as editors of its shared list (PRD story 70).
    """
    from lists.models import ListMembership

    if watchlist.owner_id == user.id:
        return ListMembership.Role.OWNER
    role = ListMembership.objects.filter(watchlist=watchlist, user=user).values_list("role", flat=True).first()
    if role is None and watchlist.group_id and is_group_member(user, watchlist.group):
        return ListMembership.Role.EDITOR
    return role


def visible_lists_for(user):
    """Lists `user` may open, as one query. Views filter with this so anything else is a 404."""
    from django.db.models import Q

    from friends.selectors import friends_of
    from lists.models import WatchList

    return WatchList.objects.filter(
        Q(owner=user)
        | Q(memberships__user=user)
        | Q(group__memberships__user=user)
        | Q(visibility=WatchList.Visibility.PUBLIC)
        | Q(visibility=WatchList.Visibility.FRIENDS, owner__in=friends_of(user))
    ).distinct()


def editable_lists_for(user):
    """Lists `user` may add titles to (owner or editor); shown in the "+ List" menu.

    Group shared lists are left out for now; the group page (Phase 11) adds them.
    """
    from django.db.models import Q

    from lists.models import ListMembership, WatchList

    return WatchList.objects.filter(
        Q(owner=user)
        | Q(memberships__user=user, memberships__role=ListMembership.Role.EDITOR),
        group__isnull=True,
    ).distinct()


def can_view_list(user, watchlist):
    if _role(user, watchlist) is not None:
        return True
    if watchlist.visibility == watchlist.Visibility.PUBLIC:
        return True
    if watchlist.visibility == watchlist.Visibility.FRIENDS:
        return are_friends(user, watchlist.owner)
    return False


def can_edit_list(user, watchlist):
    """Add and remove titles, and write notes: the owner or an editor."""
    return _role(user, watchlist) in ("owner", "editor")


def can_manage_list(user, watchlist):
    """Rename, delete, change visibility and manage members: the owner only.

    A group's shared list is managed through its group, never on its own (so it can't be
    deleted or shared separately from the group).
    """
    return watchlist.owner_id == user.id and watchlist.group_id is None


# --- Watch groups (PRD stories 62-76) ---

def is_group_member(user, group):
    return group.memberships.filter(user=user).exists()


def is_group_admin(user, group):
    return group.memberships.filter(user=user, role="admin").exists()

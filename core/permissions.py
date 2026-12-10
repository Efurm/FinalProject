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

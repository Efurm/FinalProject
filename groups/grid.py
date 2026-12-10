"""The member-by-title grid for a watch group (PRD stories 71-72)."""

from tracking.models import WatchEntry


def group_member_statuses(group, items):
    """{(user_id, media_item_id): status} for every member of `group`, for `items` only.

    THE ONE PRIVACY EXCEPTION (PRD story 71, RESEARCH.md "Privacy exception"): group members
    always see each other's status for titles on the group's shared list, even when a member's
    activity setting is "Only me". Callers must pass only the shared list's titles, so nothing
    else about a private member is revealed. Everywhere else, use core.permissions.can_see_activity.
    """
    member_ids = group.memberships.values("user_id")
    return {
        (user_id, media_item_id): status
        for user_id, media_item_id, status in WatchEntry.objects.filter(
            user_id__in=member_ids, media_item__in=items
        ).values_list("user_id", "media_item_id", "status")
    }


def build_grid(group, viewer):
    """Rows are the shared-list titles (in the order added); columns are the members, viewer first.

    Returns {"columns": [users], "rows": [{"item": MediaItem, "cells": [status or ""]}]}.
    Each cell comes from that member's own tracking, so it updates when they change it.
    """
    members = [m.user for m in group.memberships.select_related("user").order_by("user__username")]
    columns = [viewer] + [user for user in members if user != viewer]
    items = [i.media_item for i in group.shared_list.items.select_related("media_item").order_by("added_at", "pk")]
    statuses = group_member_statuses(group, items)
    rows = [
        {"item": item, "cells": [statuses.get((user.pk, item.pk), "") for user in columns]}
        for item in items
    ]
    return {"columns": columns, "rows": rows}

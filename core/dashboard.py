"""Data for the dashboard's Friends card (PRD story 44)."""

from core.permissions import can_see_activity
from friends import selectors
from tracking.models import WatchEntry

WATCHING_PREVIEW = 4


def friends_card_context(user):
    """Pending requests, then each friend with what they're watching and titles in common.

    Activity (watching posters, in-common count) appears only when can_see_activity allows.
    """
    rows = []
    for friend in selectors.friends_of(user):
        visible = can_see_activity(user, friend)
        row = {"friend": friend, "visible": visible}
        if visible:
            row["watching"] = list(
                WatchEntry.objects.filter(user=friend, status=WatchEntry.Status.WATCHING)
                .select_related("media_item")
                .order_by("-updated_at")[:WATCHING_PREVIEW]
            )
            row["in_common_count"] = selectors.titles_in_common(user, friend).count()
        rows.append(row)
    incoming = selectors.incoming_requests(user)
    return {"friend_rows": rows, "incoming": incoming, "friend_request_count": incoming.count()}

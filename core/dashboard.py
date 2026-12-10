"""Data for the dashboard's Friends and Collaborative lists cards (PRD stories 44, 47-61)."""

from core.permissions import can_see_activity
from friends import selectors
from tracking.models import WatchEntry

WATCHING_PREVIEW = 4
LISTS_PREVIEW = 6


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


def lists_card_context(user):
    """The dashboard Collaborative lists card: lists you own or share, with members and posters."""
    from django.db.models import Count

    from lists.models import ListMembership

    memberships = (
        ListMembership.objects.filter(user=user)
        .select_related("watchlist", "watchlist__owner")
        .annotate(item_count=Count("watchlist__items"))
        .order_by("watchlist__name")[:LISTS_PREVIEW]
    )
    cards = []
    for membership in memberships:
        watchlist = membership.watchlist
        cards.append({
            "watchlist": watchlist,
            "role": membership,
            "item_count": membership.item_count,
            "members": [m.user for m in watchlist.memberships.select_related("user").order_by("user__username")[:4]],
            "posters": [i.media_item for i in watchlist.items.select_related("media_item").order_by("-added_at")[:3]],
        })
    return {"list_cards": cards}

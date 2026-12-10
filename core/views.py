from django.contrib.auth.decorators import login_not_required
from django.shortcuts import render

from core.dashboard import friends_card_context, groups_card_context, lists_card_context
from tracking.models import WatchEntry
from tracking.views import my_titles_context

DASHBOARD_LIMIT = 6


@login_not_required
def home(request):
    """Landing page for visitors; the dashboard for logged-in users (PRD stories 32-34)."""
    if not request.user.is_authenticated:
        return render(request, "core/home.html")

    entries = WatchEntry.objects.filter(user=request.user).select_related("media_item")
    continue_watching = entries.filter(status=WatchEntry.Status.WATCHING).order_by("-updated_at")[
        :DASHBOARD_LIMIT
    ]
    recently_completed = (
        entries.filter(status=WatchEntry.Status.COMPLETED)
        # By completion time, not last edit, so re-rating an old title never moves it (story 32).
        .order_by("-completed_at")[:DASHBOARD_LIMIT]
    )
    context = {
        "continue_watching": continue_watching,
        "recently_completed": recently_completed,
        # The My titles card: same tabs and table as the My Titles page, without changing the address bar.
        **my_titles_context(request.user, WatchEntry.Status.WATCHING, embedded=True),
        **friends_card_context(request.user),
        **lists_card_context(request.user),
        **groups_card_context(request.user),
    }
    return render(request, "core/dashboard.html", context)


@login_not_required
def about(request):
    """Public page explaining Watchparty and crediting TMDB."""
    return render(request, "core/about.html")

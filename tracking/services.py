from django.utils import timezone

from .models import WatchEntry


def set_status(user, media_item, status):
    """Create or update the user's entry for a title. The single place status rules live.

    - Becoming Completed records completed_at, unless it was already Completed (PRD story 32).
    - Any other status clears completed_at.
    - The rating is never changed here, so status changes never lose it (story 31).
    """
    entry, created = WatchEntry.objects.get_or_create(
        user=user, media_item=media_item, defaults={"status": status}
    )
    was_completed = not created and entry.status == WatchEntry.Status.COMPLETED

    entry.status = status
    if status == WatchEntry.Status.COMPLETED:
        if not was_completed or entry.completed_at is None:
            entry.completed_at = timezone.now()
    else:
        entry.completed_at = None
    entry.save()
    return entry

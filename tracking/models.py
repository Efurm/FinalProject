from django.conf import settings
from django.db import models
from django.db.models import Q

from catalog.models import MediaItem


class WatchEntry(models.Model):
    """One user's status and rating for one title. At most one per user per title."""

    class Status(models.TextChoices):
        PLANNED = "planned", "Planned"
        WATCHING = "watching", "Watching"
        COMPLETED = "completed", "Completed"
        DROPPED = "dropped", "Dropped"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="watch_entries")
    media_item = models.ForeignKey(MediaItem, on_delete=models.CASCADE, related_name="watch_entries")
    status = models.CharField(max_length=10, choices=Status.choices)
    rating = models.PositiveSmallIntegerField(null=True, blank=True)
    # Set when the status becomes Completed, cleared otherwise (managed by tracking.services).
    completed_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            # One status per user per title (PRD story 35).
            models.UniqueConstraint(fields=["user", "media_item"], name="unique_watch_entry"),
            models.CheckConstraint(
                condition=Q(rating__isnull=True) | Q(rating__gte=1, rating__lte=10),
                name="rating_between_1_and_10",
            ),
        ]
        indexes = [models.Index(fields=["user", "status"])]

    def __str__(self):
        return f"{self.user} · {self.media_item} · {self.status}"

from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Greatest, Least


class FriendRequest(models.Model):
    """A friend request, and (once accepted) the friendship itself. One row per pair."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"

    from_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="friend_requests_sent"
    )
    to_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="friend_requests_received"
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            # No friending yourself (PRD story 43).
            models.CheckConstraint(condition=~Q(from_user=F("to_user")), name="no_self_friend"),
            # One row per pair, whichever direction (story 42). Verified on SQLite (RESEARCH.md Q4).
            models.UniqueConstraint(Least("from_user", "to_user"), Greatest("from_user", "to_user"),
                                    name="unique_friend_pair"),
        ]

    def __str__(self):
        return f"{self.from_user} → {self.to_user} ({self.status})"

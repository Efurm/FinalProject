from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower

from .managers import UserManager


class User(AbstractUser):
    """Watchparty user: Django's username/password user plus a privacy setting."""

    class ActivityVisibility(models.TextChoices):
        FRIENDS = "friends", "Friends"
        ONLY_ME = "only_me", "Only me"

    activity_visibility = models.CharField(
        max_length=10,
        choices=ActivityVisibility.choices,
        default=ActivityVisibility.FRIENDS,
        help_text="Who can see this user's tracked titles and ratings.",
    )

    objects = UserManager()

    class Meta:
        constraints = [
            # Usernames are unique regardless of capitals (PRD story 2), so
            # "MayaChen" blocks "mayachen". Capitals are still kept for display.
            models.UniqueConstraint(Lower("username"), name="unique_username_ci"),
        ]

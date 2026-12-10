from django.conf import settings
from django.db import models
from django.db.models.functions import Lower

from catalog.models import MediaItem


class WatchList(models.Model):
    """A named list of titles. Owned by one user; shared with friends in Phase 9."""

    class Visibility(models.TextChoices):
        PRIVATE = "private", "Private"
        FRIENDS = "friends", "Friends"
        PUBLIC = "public", "Public"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="owned_lists")
    name = models.CharField(max_length=100)
    visibility = models.CharField(max_length=10, choices=Visibility.choices, default=Visibility.PRIVATE)
    created_at = models.DateTimeField(auto_now_add=True)
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL, through="ListMembership", related_name="watch_lists"
    )
    # Set only for a watch group's shared list. Linked from the list side so that deleting
    # a group always deletes its shared list (see IMPLEMENTATION_PLAN.md, "Models").
    group = models.OneToOneField(
        "groups.WatchGroup", null=True, blank=True, on_delete=models.CASCADE, related_name="shared_list"
    )

    class Meta:
        constraints = [
            # One list per name per owner, ignoring capitals (PRD story 48). Verified on SQLite.
            models.UniqueConstraint("owner", Lower("name"), name="unique_list_name_per_owner_ci"),
        ]

    def __str__(self):
        return self.name


class ListMembership(models.Model):
    class Role(models.TextChoices):
        OWNER = "owner", "Owner"
        EDITOR = "editor", "Editor"
        VIEWER = "viewer", "Viewer"

    watchlist = models.ForeignKey(WatchList, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="list_memberships")
    role = models.CharField(max_length=10, choices=Role.choices)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["watchlist", "user"], name="unique_list_member")]


class ListItem(models.Model):
    watchlist = models.ForeignKey(WatchList, on_delete=models.CASCADE, related_name="items")
    media_item = models.ForeignKey(MediaItem, on_delete=models.CASCADE, related_name="list_items")
    # Kept if the user who added it is deleted; shown as "a deleted user".
    added_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    added_at = models.DateTimeField(auto_now_add=True)
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        # A title appears at most once per list (PRD story 59).
        constraints = [models.UniqueConstraint(fields=["watchlist", "media_item"], name="unique_list_item")]

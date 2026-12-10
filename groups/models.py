from django.conf import settings
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower


class WatchGroup(models.Model):
    """A small group that watches together. Named WatchGroup to avoid confusion with auth.Group.

    Its shared list is a lists.WatchList linked back through WatchList.group.
    """

    name = models.CharField(max_length=100)
    description = models.CharField(max_length=200, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="created_groups")
    created_at = models.DateTimeField(auto_now_add=True)
    members = models.ManyToManyField(settings.AUTH_USER_MODEL, through="GroupMembership", related_name="watch_groups")

    class Meta:
        constraints = [
            # Group names are unique per creator, ignoring capitals (PRD story 63).
            models.UniqueConstraint("created_by", Lower("name"), name="unique_group_name_per_creator_ci"),
        ]

    def __str__(self):
        return self.name


class GroupMembership(models.Model):
    class Role(models.TextChoices):
        ADMIN = "admin", "Admin"
        MEMBER = "member", "Member"

    group = models.ForeignKey(WatchGroup, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="group_memberships")
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.MEMBER)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["group", "user"], name="unique_group_member"),
            # Exactly one admin per group (PRD story 64). Verified on SQLite (RESEARCH.md).
            models.UniqueConstraint(fields=["group"], condition=Q(role="admin"), name="one_admin_per_group"),
        ]


class GroupInvite(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        DECLINED = "declined", "Declined"

    group = models.ForeignKey(WatchGroup, on_delete=models.CASCADE, related_name="invites")
    invited_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="group_invites")
    invited_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            # One pending invite per person per group; declined/accepted ones are kept (PRD story 66).
            models.UniqueConstraint(fields=["group", "invited_user"], condition=Q(status="pending"),
                                    name="one_pending_invite"),
        ]

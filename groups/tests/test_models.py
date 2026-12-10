from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase

from groups.models import GroupInvite, GroupMembership, WatchGroup

User = get_user_model()


class GroupDatabaseRulesTests(TestCase):
    """PRD stories 63, 64 and 66: one admin, unique names per creator, one pending invite, one membership."""

    @classmethod
    def setUpTestData(cls):
        cls.maya, cls.sam, cls.priya = (
            User.objects.create_user(username=n, password="pw-12345-abc") for n in ("MayaChen", "SamOkafor", "PriyaPatel")
        )

    def assert_rejected(self, label, create):
        with self.subTest(label), self.assertRaises(IntegrityError), transaction.atomic():
            create()

    def test_group_rules_are_enforced_by_the_database(self):
        club = WatchGroup.objects.create(name="Friday Movie Club", created_by=self.maya)
        GroupMembership.objects.create(group=club, user=self.maya, role="admin")
        GroupMembership.objects.create(group=club, user=self.sam, role="member")

        self.assert_rejected("second admin", lambda: GroupMembership.objects.create(group=club, user=self.priya, role="admin"))
        self.assert_rejected("duplicate membership", lambda: GroupMembership.objects.create(group=club, user=self.sam, role="member"))
        self.assert_rejected("same creator, same name ignoring capitals",
                             lambda: WatchGroup.objects.create(name="friday movie club", created_by=self.maya))
        WatchGroup.objects.create(name="Friday Movie Club", created_by=self.sam)  # another creator may reuse it

        GroupInvite.objects.create(group=club, invited_user=self.priya, invited_by=self.maya)
        self.assert_rejected("second pending invite",
                             lambda: GroupInvite.objects.create(group=club, invited_user=self.priya, invited_by=self.maya))
        GroupInvite.objects.filter(invited_user=self.priya).update(status="declined")
        GroupInvite.objects.create(group=club, invited_user=self.priya, invited_by=self.maya)  # declined doesn't block

        self.assertEqual(club.memberships.filter(role="admin").count(), 1)

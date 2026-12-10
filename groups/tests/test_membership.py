from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from groups.models import GroupMembership, WatchGroup
from lists.models import WatchList

User = get_user_model()


def make_group(admin, members=(), name="Friday Movie Club"):
    group = WatchGroup.objects.create(name=name, created_by=admin)
    GroupMembership.objects.create(group=group, user=admin, role="admin")
    for member in members:
        GroupMembership.objects.create(group=group, user=member, role="member")
    WatchList.objects.create(owner=admin, name=name, group=group)
    return group


class LeaveAndRemoveTests(TestCase):
    """PRD stories 74-75: members can leave; only the admin removes people; the admin can't leave."""

    @classmethod
    def setUpTestData(cls):
        cls.maya, cls.sam, cls.priya = (
            User.objects.create_user(username=n, password="pw-12345-abc") for n in ("MayaChen", "SamOkafor", "PriyaPatel")
        )
        cls.club = make_group(cls.maya, [cls.sam, cls.priya])

    def is_member(self, user):
        return GroupMembership.objects.filter(group=self.club, user=user).exists()

    def test_members_leave_admin_cannot_and_only_admin_removes_others(self):
        # A member can leave.
        self.client.force_login(self.sam)
        self.client.post(reverse("groups:leave", args=[self.club.pk]))
        self.assertFalse(self.is_member(self.sam))

        # The admin can't leave (they delete the group instead).
        self.client.force_login(self.maya)
        self.assertEqual(self.client.post(reverse("groups:leave", args=[self.club.pk])).status_code, 400)
        self.assertTrue(self.is_member(self.maya))

        # A member can't remove anyone.
        GroupMembership.objects.create(group=self.club, user=self.sam, role="member")
        self.client.force_login(self.priya)
        response = self.client.post(reverse("groups:remove_member", args=[self.club.pk, self.sam.pk]))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(self.is_member(self.sam))

        # The admin removes a member, but can't remove themselves.
        self.client.force_login(self.maya)
        self.client.post(reverse("groups:remove_member", args=[self.club.pk, self.sam.pk]))
        self.assertFalse(self.is_member(self.sam))
        response = self.client.post(reverse("groups:remove_member", args=[self.club.pk, self.maya.pk]))
        self.assertEqual(response.status_code, 400)
        self.assertTrue(self.is_member(self.maya))


class DeleteGroupTests(TestCase):
    """PRD story 76: only the admin deletes a group, and everything belonging to it goes too."""

    @classmethod
    def setUpTestData(cls):
        from django.utils import timezone

        from catalog.models import MediaItem
        from groups.models import GroupInvite
        from lists.models import ListItem

        cls.maya, cls.sam, cls.priya = (
            User.objects.create_user(username=n, password="pw-12345-abc") for n in ("MayaChen", "SamOkafor", "PriyaPatel")
        )
        cls.club = make_group(cls.maya, [cls.sam])
        item = MediaItem.objects.create(media_type="movie", tmdb_id=1, title="Dune: Part Two", last_fetched_at=timezone.now())
        ListItem.objects.create(watchlist=cls.club.shared_list, media_item=item, added_by=cls.sam)
        GroupInvite.objects.create(group=cls.club, invited_user=cls.priya, invited_by=cls.maya)

    def test_only_admin_deletes_and_shared_list_memberships_and_invites_go_too(self):
        from catalog.models import MediaItem
        from groups.models import GroupInvite
        from lists.models import ListItem

        url = reverse("groups:delete", args=[self.club.pk])

        self.client.force_login(self.sam)  # a member
        self.assertEqual(self.client.post(url, headers={"HX-Request": "true"}).status_code, 403)
        self.assertTrue(WatchGroup.objects.filter(pk=self.club.pk).exists())

        self.client.force_login(self.maya)  # the admin
        response = self.client.post(url, headers={"HX-Request": "true"})
        self.assertEqual(response["HX-Redirect"], reverse("groups:index"))

        self.assertFalse(WatchGroup.objects.filter(pk=self.club.pk).exists())
        self.assertFalse(WatchList.objects.filter(group_id=self.club.pk).exists())
        self.assertFalse(ListItem.objects.exists())
        self.assertFalse(GroupMembership.objects.filter(group_id=self.club.pk).exists())
        self.assertFalse(GroupInvite.objects.exists())
        self.assertTrue(MediaItem.objects.exists())  # stored titles are shared and stay

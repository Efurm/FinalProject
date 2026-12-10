from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalog.models import MediaItem
from friends.models import FriendRequest
from groups.models import GroupInvite, GroupMembership, WatchGroup
from lists.models import ListItem, ListMembership, WatchList
from tracking.models import WatchEntry

User = get_user_model()


class AdminDeletesUserTests(TestCase):
    """PRD "Deletion rules": when an admin deletes a user, everything of theirs goes with them,
    except items they added to other people's lists, which stay as "added by a deleted user"."""

    @classmethod
    def setUpTestData(cls):
        names = ("Doomed", "MayaChen", "SamOkafor", "PriyaPatel", "LeoMartins")
        cls.doomed, cls.maya, cls.sam, cls.priya, cls.leo = (
            User.objects.create_user(username=n, password="pw-12345-abc") for n in names
        )
        now = timezone.now()
        dune, arcane, frieren = (
            MediaItem.objects.create(media_type=t, tmdb_id=i, title=n, last_fetched_at=now)
            for t, i, n in (("movie", 1, "Dune: Part Two"), ("tv", 2, "Arcane"), ("tv", 3, "Frieren"))
        )
        cls.media_ids = [dune.pk, arcane.pk, frieren.pk]

        # Tracked titles.
        WatchEntry.objects.create(user=cls.doomed, media_item=dune, status="completed", rating=9, completed_at=now)
        WatchEntry.objects.create(user=cls.maya, media_item=dune, status="watching")  # someone else's: stays

        # Friendships in both directions, plus a pending request.
        FriendRequest.objects.create(from_user=cls.doomed, to_user=cls.maya, status="accepted")
        FriendRequest.objects.create(from_user=cls.sam, to_user=cls.doomed, status="accepted")
        FriendRequest.objects.create(from_user=cls.priya, to_user=cls.doomed)
        FriendRequest.objects.create(from_user=cls.maya, to_user=cls.sam, status="accepted")  # unrelated: stays

        # A list the doomed user owns, with a member and an item.
        cls.owned = WatchList.objects.create(owner=cls.doomed, name="Doomed's picks")
        ListMembership.objects.create(watchlist=cls.owned, user=cls.doomed, role="owner")
        ListMembership.objects.create(watchlist=cls.owned, user=cls.maya, role="editor")
        ListItem.objects.create(watchlist=cls.owned, media_item=arcane, added_by=cls.maya)

        # Someone else's list where the doomed user is an editor and added an item.
        cls.mayas = WatchList.objects.create(owner=cls.maya, name="Anime night picks")
        ListMembership.objects.create(watchlist=cls.mayas, user=cls.maya, role="owner")
        ListMembership.objects.create(watchlist=cls.mayas, user=cls.doomed, role="editor")
        cls.their_item = ListItem.objects.create(watchlist=cls.mayas, media_item=frieren, added_by=cls.doomed,
                                                 note="Start here")

        # A group the doomed user admins: members, a shared list with an item, a pending invite.
        cls.admin_group = WatchGroup.objects.create(name="Doomed's club", created_by=cls.doomed)
        GroupMembership.objects.create(group=cls.admin_group, user=cls.doomed, role="admin")
        GroupMembership.objects.create(group=cls.admin_group, user=cls.sam, role="member")
        shared = WatchList.objects.create(owner=cls.doomed, name="Doomed's club", group=cls.admin_group)
        ListItem.objects.create(watchlist=shared, media_item=dune, added_by=cls.sam)
        GroupInvite.objects.create(group=cls.admin_group, invited_user=cls.leo, invited_by=cls.doomed)

        # Another group the doomed user is a member of, plus an invite they received there.
        cls.other_group = WatchGroup.objects.create(name="Friday Movie Club", created_by=cls.maya)
        GroupMembership.objects.create(group=cls.other_group, user=cls.maya, role="admin")
        GroupMembership.objects.create(group=cls.other_group, user=cls.doomed, role="member")
        WatchList.objects.create(owner=cls.maya, name="Friday Movie Club", group=cls.other_group)
        cls.third_group = WatchGroup.objects.create(name="Anime Sundays", created_by=cls.maya)
        GroupMembership.objects.create(group=cls.third_group, user=cls.maya, role="admin")
        GroupInvite.objects.create(group=cls.third_group, invited_user=cls.doomed, invited_by=cls.maya)

    def test_deleting_a_user_removes_their_things_and_keeps_items_they_added_elsewhere(self):
        doomed_id = self.doomed.pk
        self.doomed.delete()  # what the Django admin does

        # Everything of theirs is gone.
        self.assertFalse(WatchEntry.objects.filter(user_id=doomed_id).exists())
        self.assertFalse(FriendRequest.objects.filter(from_user_id=doomed_id).exists())
        self.assertFalse(FriendRequest.objects.filter(to_user_id=doomed_id).exists())
        self.assertFalse(ListMembership.objects.filter(user_id=doomed_id).exists())
        self.assertFalse(GroupMembership.objects.filter(user_id=doomed_id).exists())
        self.assertFalse(GroupInvite.objects.filter(invited_user_id=doomed_id).exists())
        self.assertFalse(GroupInvite.objects.filter(invited_by_id=doomed_id).exists())

        # Their owned list (with its memberships and items) and their administered group
        # (with its shared list, memberships and invites) are gone.
        self.assertFalse(WatchList.objects.filter(pk=self.owned.pk).exists())
        self.assertFalse(WatchGroup.objects.filter(pk=self.admin_group.pk).exists())
        self.assertFalse(WatchList.objects.filter(name="Doomed's club").exists())
        self.assertFalse(GroupMembership.objects.filter(group_id=self.admin_group.pk).exists())

        # Other people's data stays.
        self.assertTrue(WatchEntry.objects.filter(user=self.maya).exists())
        self.assertTrue(FriendRequest.objects.filter(from_user=self.maya, to_user=self.sam).exists())
        self.assertTrue(WatchGroup.objects.filter(pk=self.other_group.pk).exists())
        self.assertTrue(WatchList.objects.filter(group=self.other_group).exists())
        self.assertEqual(MediaItem.objects.filter(pk__in=self.media_ids).count(), 3)

        # Items they added to someone else's list stay, credited to "a deleted user".
        self.their_item.refresh_from_db()
        self.assertIsNone(self.their_item.added_by)
        self.assertEqual(self.their_item.note, "Start here")
        self.client.force_login(self.maya)
        page = self.client.get(reverse("lists:detail", args=[self.mayas.pk]))
        self.assertContains(page, "added by a deleted user")
        self.assertContains(page, "Frieren")

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from catalog.models import MediaItem
from friends.models import FriendRequest
from groups.grid import build_grid
from groups.models import GroupMembership, WatchGroup
from lists.models import ListItem, WatchList
from tracking.models import WatchEntry

User = get_user_model()


class MemberGridTests(TestCase):
    """PRD stories 71-72: the grid shows every member's status for each shared-list title,
    even for "Only me" members, but nothing beyond the shared list."""

    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")
        cls.priya = User.objects.create_user(username="PriyaPatel", password="pw-12345-abc",
                                             activity_visibility="only_me")
        for friend in (cls.sam, cls.priya):
            FriendRequest.objects.create(from_user=cls.maya, to_user=friend, status="accepted")

        cls.club = WatchGroup.objects.create(name="Friday Movie Club", created_by=cls.maya)
        for user, role in ((cls.maya, "admin"), (cls.sam, "member"), (cls.priya, "member")):
            GroupMembership.objects.create(group=cls.club, user=user, role=role)
        shared = WatchList.objects.create(owner=cls.maya, name="Friday Movie Club", group=cls.club)

        now = timezone.now()
        cls.dune, cls.frieren, cls.secret = (
            MediaItem.objects.create(media_type=t, tmdb_id=i, title=n, last_fetched_at=now)
            for t, i, n in (("movie", 1, "Dune: Part Two"), ("tv", 2, "Frieren"), ("tv", 3, "Secret Show"))
        )
        ListItem.objects.create(watchlist=shared, media_item=cls.dune, added_by=cls.maya)
        ListItem.objects.create(watchlist=shared, media_item=cls.frieren, added_by=cls.sam)

        WatchEntry.objects.create(user=cls.maya, media_item=cls.dune, status="completed")
        WatchEntry.objects.create(user=cls.sam, media_item=cls.dune, status="watching")
        WatchEntry.objects.create(user=cls.priya, media_item=cls.frieren, status="watching")
        WatchEntry.objects.create(user=cls.priya, media_item=cls.secret, status="completed")  # not on the list

    def test_grid_shows_each_members_status_including_only_me_but_only_shared_titles(self):
        grid = build_grid(self.club, self.maya)

        self.assertEqual(grid["columns"], [self.maya, self.priya, self.sam])  # you first
        self.assertEqual(
            [(row["item"].title, row["cells"]) for row in grid["rows"]],
            [
                ("Dune: Part Two", ["completed", "", "watching"]),
                ("Frieren", ["", "watching", ""]),  # Priya is "Only me" but still shown here
            ],
        )
        self.assertNotIn("Secret Show", [row["item"].title for row in grid["rows"]])

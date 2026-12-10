from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from catalog.models import MediaItem
from lists.models import ListItem, WatchList

User = get_user_model()


class ListDatabaseRulesTests(TestCase):
    """PRD stories 48 and 59: list names unique per owner (ignoring capitals); a title once per list."""

    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")
        cls.item = MediaItem.objects.create(media_type="movie", tmdb_id=940721, title="Godzilla Minus One",
                                            last_fetched_at=timezone.now())

    def test_name_unique_per_owner_ignoring_capitals_and_title_once_per_list(self):
        horror = WatchList.objects.create(owner=self.maya, name="Horror Month")

        with self.subTest("same owner, different capitals"), self.assertRaises(IntegrityError), transaction.atomic():
            WatchList.objects.create(owner=self.maya, name="horror month")

        WatchList.objects.create(owner=self.sam, name="Horror Month")  # another owner may reuse it

        ListItem.objects.create(watchlist=horror, media_item=self.item, added_by=self.maya)
        with self.subTest("same title twice"), self.assertRaises(IntegrityError), transaction.atomic():
            ListItem.objects.create(watchlist=horror, media_item=self.item, added_by=self.sam)

        self.assertEqual(WatchList.objects.count(), 2)
        self.assertEqual(ListItem.objects.count(), 1)


class MembershipRuleTests(TestCase):
    def test_a_user_is_a_member_of_a_list_at_most_once(self):
        from lists.models import ListMembership

        maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        watchlist = WatchList.objects.create(owner=maya, name="Comfort rewatches")
        ListMembership.objects.create(watchlist=watchlist, user=maya, role="owner")
        with self.assertRaises(IntegrityError), transaction.atomic():
            ListMembership.objects.create(watchlist=watchlist, user=maya, role="editor")

    def test_label(self):
        maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        self.assertEqual(str(WatchList.objects.create(owner=maya, name="Comfort rewatches")), "Comfort rewatches")

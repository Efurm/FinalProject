from django.contrib.auth import get_user_model
from django.test import TestCase

from friends.models import FriendRequest
from friends.selectors import are_friends, friends_of

User = get_user_model()


class SelectorTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.maya, cls.sam, cls.priya, cls.leo = (
            User.objects.create_user(username=name, password="pw-12345-abc")
            for name in ("MayaChen", "SamOkafor", "PriyaPatel", "LeoMartins")
        )
        FriendRequest.objects.create(from_user=cls.maya, to_user=cls.sam, status="accepted")   # Maya sent
        FriendRequest.objects.create(from_user=cls.leo, to_user=cls.maya, status="accepted")   # Leo sent
        FriendRequest.objects.create(from_user=cls.priya, to_user=cls.maya)                    # pending

    def test_friends_of_includes_both_directions_and_excludes_pending(self):
        self.assertEqual(list(friends_of(self.maya)), [self.leo, self.sam])
        self.assertEqual(list(friends_of(self.priya)), [])

    def test_are_friends_is_symmetric_and_ignores_pending(self):
        self.assertTrue(are_friends(self.maya, self.sam))
        self.assertTrue(are_friends(self.sam, self.maya))
        self.assertFalse(are_friends(self.maya, self.priya))

    def test_label(self):
        self.assertEqual(str(FriendRequest.objects.get(from_user=self.priya)), "PriyaPatel → MayaChen (pending)")


class TitlesInCommonTests(TestCase):
    """PRD story 44: "in common" means titles both users have completed."""

    @classmethod
    def setUpTestData(cls):
        from django.utils import timezone

        from catalog.models import MediaItem
        from tracking.models import WatchEntry

        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")
        now = timezone.now()

        def both(tmdb_id, title, maya_status, sam_status):
            item = MediaItem.objects.create(media_type="tv", tmdb_id=tmdb_id, title=title, last_fetched_at=now)
            WatchEntry.objects.create(user=cls.maya, media_item=item, status=maya_status)
            WatchEntry.objects.create(user=cls.sam, media_item=item, status=sam_status)

        both(1, "Arcane", "completed", "completed")        # counts
        both(2, "Severance", "completed", "completed")     # counts
        both(3, "Shōgun", "completed", "watching")         # Sam hasn't finished
        both(4, "The Bear", "watching", "watching")        # neither finished
        both(5, "Ted Lasso", "completed", "dropped")       # Sam quit
        both(6, "Andor", "planned", "completed")           # Maya hasn't watched
        solo = MediaItem.objects.create(media_type="tv", tmdb_id=7, title="Fallout", last_fetched_at=now)
        WatchEntry.objects.create(user=cls.maya, media_item=solo, status="completed")  # only Maya

    def test_only_titles_both_users_completed_count(self):
        from friends.selectors import titles_in_common

        self.assertEqual([item.title for item in titles_in_common(self.maya, self.sam)], ["Arcane", "Severance"])
        self.assertEqual([item.title for item in titles_in_common(self.sam, self.maya)], ["Arcane", "Severance"])

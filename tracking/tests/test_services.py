from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from catalog.models import MediaItem
from tracking.models import WatchEntry
from tracking.services import set_status

User = get_user_model()


class SetStatusManagesCompletedAtTests(TestCase):
    """PRD stories 31 and 32: completion time is recorded automatically; ratings are never lost."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.dune = MediaItem.objects.create(
            media_type="movie", tmdb_id=693134, title="Dune: Part Two", last_fetched_at=timezone.now()
        )

    def test_completed_at_follows_status_and_rating_is_never_changed(self):
        # Start tracked as Watching with a rating already stored (e.g. from an earlier watch).
        WatchEntry.objects.create(user=self.user, media_item=self.dune, status="watching", rating=9)

        # Becoming Completed records the time.
        entry = set_status(self.user, self.dune, "completed")
        self.assertIsNotNone(entry.completed_at)
        self.assertEqual(entry.rating, 9)
        first_completed_at = entry.completed_at

        # Choosing Completed again keeps the original time (pretend it was a week ago).
        WatchEntry.objects.filter(pk=entry.pk).update(completed_at=first_completed_at - timedelta(days=7))
        entry = set_status(self.user, self.dune, "completed")
        self.assertEqual(entry.completed_at, first_completed_at - timedelta(days=7))
        self.assertEqual(entry.rating, 9)

        # Changing to anything else clears the time, but keeps the rating.
        entry = set_status(self.user, self.dune, "watching")
        self.assertIsNone(entry.completed_at)
        self.assertEqual(entry.rating, 9)

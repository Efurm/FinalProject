from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from catalog.models import MediaItem
from tracking.models import WatchEntry

User = get_user_model()


class DatabaseRuleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.item = MediaItem.objects.create(
            media_type="tv", tmdb_id=126308, title="Shōgun", last_fetched_at=timezone.now()
        )

    def test_duplicate_media_item_is_rejected(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            MediaItem.objects.create(media_type="tv", tmdb_id=126308, title="Dup", last_fetched_at=timezone.now())

    def test_same_tmdb_id_for_movie_and_tv_is_allowed(self):
        MediaItem.objects.create(media_type="movie", tmdb_id=126308, title="Different", last_fetched_at=timezone.now())
        self.assertEqual(MediaItem.objects.filter(tmdb_id=126308).count(), 2)

    def test_second_entry_for_same_user_and_title_is_rejected(self):
        WatchEntry.objects.create(user=self.user, media_item=self.item, status="watching")
        with self.assertRaises(IntegrityError), transaction.atomic():
            WatchEntry.objects.create(user=self.user, media_item=self.item, status="planned")

    def test_rating_outside_1_to_10_is_rejected(self):
        for rating in (0, 11):
            with self.subTest(rating=rating), self.assertRaises(IntegrityError), transaction.atomic():
                WatchEntry.objects.create(user=self.user, media_item=self.item, status="completed", rating=rating)

    def test_rating_1_10_and_empty_are_allowed(self):
        other = User.objects.create_user(username="sam", password="pw-12345-abc")
        third = User.objects.create_user(username="priya", password="pw-12345-abc")
        for user, rating in ((self.user, 1), (other, 10), (third, None)):
            WatchEntry.objects.create(user=user, media_item=self.item, status="completed", rating=rating)
        self.assertEqual(WatchEntry.objects.count(), 3)

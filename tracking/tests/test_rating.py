from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalog.models import MediaItem
from tracking.models import WatchEntry

User = get_user_model()


class RatingsOnlyForCompletedAndDroppedTests(TestCase):
    """PRD story 29: rate completed or dropped titles 1-10; never planned or watching ones."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        now = timezone.now()

        def entry(tmdb_id, title, status, **extra):
            item = MediaItem.objects.create(media_type="movie", tmdb_id=tmdb_id, title=title, last_fetched_at=now)
            return WatchEntry.objects.create(user=cls.user, media_item=item, status=status, **extra)

        cls.planned = entry(1, "Poor Things", "planned")
        cls.watching = entry(2, "Furiosa", "watching")
        cls.completed = entry(3, "Dune: Part Two", "completed", completed_at=now)
        cls.dropped = entry(4, "Ted Lasso", "dropped")

    def setUp(self):
        self.client.force_login(self.user)

    def rate(self, entry, value):
        return self.client.post(
            reverse("tracking:set_rating", args=["movie", entry.media_item.tmdb_id]), {"rating": value}
        )

    def test_rating_allowed_on_completed_and_dropped_refused_on_planned_and_watching(self):
        # Planned and Watching: refused with 400, nothing saved.
        for entry in (self.planned, self.watching):
            with self.subTest(status=entry.status):
                self.assertEqual(self.rate(entry, "8").status_code, 400)
                entry.refresh_from_db()
                self.assertIsNone(entry.rating)

        # Completed and Dropped: 1-10 accepted.
        for entry, value in ((self.completed, "9"), (self.dropped, "3")):
            with self.subTest(status=entry.status):
                self.assertEqual(self.rate(entry, value).status_code, 200)
                entry.refresh_from_db()
                self.assertEqual(entry.rating, int(value))

        # An empty value clears the rating; completed_at is never touched by rating.
        completed_at = self.completed.completed_at
        self.rate(self.completed, "")
        self.completed.refresh_from_db()
        self.assertIsNone(self.completed.rating)
        self.assertEqual(self.completed.completed_at, completed_at)


def make_entry(user, tmdb_id, title, status, **extra):
    item = MediaItem.objects.create(media_type="movie", tmdb_id=tmdb_id, title=title, last_fetched_at=timezone.now())
    return WatchEntry.objects.create(user=user, media_item=item, status=status, **extra)


class RatingValidationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.entry = make_entry(cls.user, 693134, "Dune: Part Two", "completed", completed_at=timezone.now())

    def setUp(self):
        self.client.force_login(self.user)

    def test_out_of_range_or_non_integer_ratings_are_rejected(self):
        url = reverse("tracking:set_rating", args=["movie", 693134])
        for value in ("0", "11", "8.5", "abc", "-3"):
            with self.subTest(value=value):
                self.assertEqual(self.client.post(url, {"rating": value}).status_code, 400)
        self.entry.refresh_from_db()
        self.assertIsNone(self.entry.rating)

    def test_rating_returns_badge(self):
        response = self.client.post(reverse("tracking:set_rating", args=["movie", 693134]), {"rating": "9"})
        self.assertContains(response, "★ 9")
        self.assertContains(response, 'class="rating-badge"')

    def test_cannot_rate_untracked_or_other_users_titles(self):
        other = User.objects.create_user(username="sam", password="pw-12345-abc")
        make_entry(other, 872585, "Oppenheimer", "completed")
        self.assertEqual(self.client.post(reverse("tracking:set_rating", args=["movie", 872585]), {"rating": "5"}).status_code, 404)
        self.assertEqual(self.client.post(reverse("tracking:set_rating", args=["movie", 1]), {"rating": "5"}).status_code, 404)

    def test_rating_is_post_only_and_requires_login(self):
        url = reverse("tracking:set_rating", args=["movie", 693134])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.logout()
        self.assertTrue(self.client.post(url, {"rating": "5"})["Location"].startswith("/accounts/login/"))


class RatingThroughStatusChangesTests(TestCase):
    """PRD stories 30-31: the picker opens on completion; ratings survive status changes but are hidden."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="MayaChen", password="pw-12345-abc")

    def setUp(self):
        self.client.force_login(self.user)

    def status(self, tmdb_id, value):
        return self.client.post(reverse("tracking:set_status", args=["movie", tmdb_id]), {"status": value})

    def test_marking_unrated_title_completed_opens_rating_picker(self):
        make_entry(self.user, 693134, "Dune: Part Two", "watching")
        html = self.status(693134, "completed").content.decode()
        self.assertIn("☆ Rate", html)
        self.assertRegex(html, r'<details class="menu" open>\s*<summary class="stars">')

    def test_already_rated_title_does_not_reopen_picker(self):
        make_entry(self.user, 693134, "Dune: Part Two", "watching", rating=9)
        html = self.status(693134, "completed").content.decode()
        self.assertIn("★ 9", html)
        self.assertNotIn('<details class="menu" open>', html)

    def test_view_records_completed_at_through_service(self):
        entry = make_entry(self.user, 693134, "Dune: Part Two", "watching")
        self.status(693134, "completed")
        entry.refresh_from_db()
        self.assertIsNotNone(entry.completed_at)

    def test_rating_survives_completed_watching_completed_and_is_hidden_while_watching(self):
        make_entry(self.user, 693134, "Dune: Part Two", "completed", rating=9, completed_at=timezone.now())

        watching = self.status(693134, "watching").content.decode()
        self.assertNotIn("★ 9", watching)
        self.assertNotIn("rating-badge", watching)
        self.assertEqual(WatchEntry.objects.get().rating, 9)

        completed = self.status(693134, "completed").content.decode()
        self.assertIn("★ 9", completed)

    def test_dropped_titles_show_rating_badge(self):
        make_entry(self.user, 693134, "Dune: Part Two", "watching")
        self.assertIn("rating-badge", self.status(693134, "dropped").content.decode())

    def test_my_titles_rows_show_rating_only_where_allowed(self):
        make_entry(self.user, 1, "Arcane", "completed", rating=10, completed_at=timezone.now())
        make_entry(self.user, 2, "Shōgun", "watching", rating=7)  # kept from before, hidden
        completed = self.client.get(reverse("tracking:my_titles") + "?status=completed").content.decode()
        watching = self.client.get(reverse("tracking:my_titles") + "?status=watching").content.decode()
        self.assertIn("★ 10", completed)
        self.assertNotIn("★ 7", watching)

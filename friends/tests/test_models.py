from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase

from friends.models import FriendRequest

User = get_user_model()


class FriendRequestDatabaseRulesTests(TestCase):
    """PRD stories 42-43: no friending yourself, and one row per pair in either direction."""

    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")

    def assert_rejected(self, label, from_user, to_user):
        with self.subTest(label), self.assertRaises(IntegrityError), transaction.atomic():
            FriendRequest.objects.create(from_user=from_user, to_user=to_user)

    def test_self_requests_and_duplicates_in_either_direction_are_rejected(self):
        self.assert_rejected("request to yourself", self.maya, self.maya)

        FriendRequest.objects.create(from_user=self.maya, to_user=self.sam)
        self.assert_rejected("second Maya -> Sam", self.maya, self.sam)
        self.assert_rejected("reverse Sam -> Maya", self.sam, self.maya)

        self.assertEqual(FriendRequest.objects.count(), 1)

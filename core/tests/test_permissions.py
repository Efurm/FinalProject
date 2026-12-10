from django.contrib.auth import get_user_model
from django.test import TestCase

from core.permissions import can_see_activity
from friends.models import FriendRequest

User = get_user_model()
FRIENDS, ONLY_ME = User.ActivityVisibility.FRIENDS, User.ActivityVisibility.ONLY_ME


class CanSeeActivityTests(TestCase):
    """PRD stories 9-10: activity is visible to yourself, and to friends unless set to "Only me"."""

    @classmethod
    def setUpTestData(cls):
        cls.viewer = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.open_friend = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")
        cls.private_friend = User.objects.create_user(
            username="PriyaPatel", password="pw-12345-abc", activity_visibility=ONLY_ME
        )
        cls.stranger = User.objects.create_user(username="LeoMartins", password="pw-12345-abc")
        cls.private_stranger = User.objects.create_user(
            username="HanaSato", password="pw-12345-abc", activity_visibility=ONLY_ME
        )
        cls.pending = User.objects.create_user(username="DiegoAlvarez", password="pw-12345-abc")
        FriendRequest.objects.create(from_user=cls.viewer, to_user=cls.open_friend, status="accepted")
        FriendRequest.objects.create(from_user=cls.private_friend, to_user=cls.viewer, status="accepted")
        FriendRequest.objects.create(from_user=cls.pending, to_user=cls.viewer)  # not accepted yet

    def test_every_case_of_the_privacy_rule(self):
        cases = [
            ("yourself", self.viewer, True),
            ("friend with Friends", self.open_friend, True),
            ("friend with Only me", self.private_friend, False),
            ("non-friend with Friends", self.stranger, False),
            ("non-friend with Only me", self.private_stranger, False),
            ("pending request only", self.pending, False),
        ]
        for label, owner, expected in cases:
            with self.subTest(label):
                self.assertIs(can_see_activity(self.viewer, owner), expected)

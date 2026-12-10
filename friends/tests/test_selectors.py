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

from django.contrib.auth import get_user_model
from django.test import TestCase

from core.permissions import can_edit_list, can_manage_list, can_view_list, visible_lists_for
from friends.models import FriendRequest
from lists.models import ListMembership, WatchList

User = get_user_model()


class ListPermissionMatrixTests(TestCase):
    """PRD stories 49 and 61: who can view, edit and manage a list, for every visibility.

    Maya owns the lists; Priya is an editor and Sam a viewer (both Maya's friends);
    Leo is Maya's friend but not a member; Hana is a stranger.
    """

    @classmethod
    def setUpTestData(cls):
        names = ("MayaChen", "PriyaPatel", "SamOkafor", "LeoMartins", "HanaSato")
        cls.owner, cls.editor, cls.viewer, cls.friend, cls.stranger = (
            User.objects.create_user(username=name, password="pw-12345-abc") for name in names
        )
        for friend in (cls.editor, cls.viewer, cls.friend):
            FriendRequest.objects.create(from_user=cls.owner, to_user=friend, status="accepted")

        cls.lists = {}
        for visibility in ("private", "friends", "public"):
            watchlist = WatchList.objects.create(owner=cls.owner, name=f"{visibility} list", visibility=visibility)
            ListMembership.objects.create(watchlist=watchlist, user=cls.owner, role="owner")
            ListMembership.objects.create(watchlist=watchlist, user=cls.editor, role="editor")
            ListMembership.objects.create(watchlist=watchlist, user=cls.viewer, role="viewer")
            cls.lists[visibility] = watchlist

    def test_view_edit_and_manage_for_every_visibility_and_viewer(self):
        T, F = True, False
        # viewer type -> {visibility: (can view, can edit, can manage)}
        expected = {
            "owner":    {"private": (T, T, T), "friends": (T, T, T), "public": (T, T, T)},
            "editor":   {"private": (T, T, F), "friends": (T, T, F), "public": (T, T, F)},
            "viewer":   {"private": (T, F, F), "friends": (T, F, F), "public": (T, F, F)},
            "friend":   {"private": (F, F, F), "friends": (T, F, F), "public": (T, F, F)},
            "stranger": {"private": (F, F, F), "friends": (F, F, F), "public": (T, F, F)},
        }
        for role, by_visibility in expected.items():
            user = getattr(self, role)
            visible = set(visible_lists_for(user))
            for visibility, (view, edit, manage) in by_visibility.items():
                watchlist = self.lists[visibility]
                with self.subTest(viewer=role, visibility=visibility):
                    self.assertEqual(
                        (can_view_list(user, watchlist), can_edit_list(user, watchlist),
                         can_manage_list(user, watchlist), watchlist in visible),
                        (view, edit, manage, view),
                    )


class ListViewStatusCodeTests(TestCase):
    """The plan's permission matrix at the view level: 200 / 403 / 404 / login redirect."""

    @classmethod
    def setUpTestData(cls):
        from django.utils import timezone

        from catalog.models import MediaItem

        names = ("MayaChen", "PriyaPatel", "SamOkafor", "LeoMartins", "HanaSato")
        cls.owner, cls.editor, cls.viewer, cls.friend, cls.stranger = (
            User.objects.create_user(username=name, password="pw-12345-abc") for name in names
        )
        for friend in (cls.editor, cls.viewer, cls.friend):
            FriendRequest.objects.create(from_user=cls.owner, to_user=friend, status="accepted")
        MediaItem.objects.create(media_type="tv", tmdb_id=1, title="Frieren", last_fetched_at=timezone.now())
        cls.lists = {}
        for visibility in ("private", "friends", "public"):
            watchlist = WatchList.objects.create(owner=cls.owner, name=f"{visibility} list", visibility=visibility)
            ListMembership.objects.create(watchlist=watchlist, user=cls.owner, role="owner")
            ListMembership.objects.create(watchlist=watchlist, user=cls.editor, role="editor")
            ListMembership.objects.create(watchlist=watchlist, user=cls.viewer, role="viewer")
            cls.lists[visibility] = watchlist

    def statuses(self, user, watchlist):
        from django.urls import reverse

        self.client.logout()
        if user is not None:
            self.client.force_login(user)
        view = self.client.get(reverse("lists:detail", args=[watchlist.pk]))
        add = self.client.post(reverse("lists:add_item", args=[watchlist.pk]), {"media_type": "tv", "tmdb_id": "1"})
        manage = self.client.post(reverse("lists:visibility", args=[watchlist.pk]), {"visibility": watchlist.visibility})
        return tuple("login" if r.status_code == 302 and "/accounts/login/" in r["Location"] else r.status_code
                     for r in (view, add, manage))

    def test_status_codes_for_every_visibility_and_viewer(self):
        ok, forbidden, hidden = 200, 403, 404
        expected = {
            "owner":     {"private": (ok, ok, ok), "friends": (ok, ok, ok), "public": (ok, ok, ok)},
            "editor":    {"private": (ok, ok, forbidden), "friends": (ok, ok, forbidden), "public": (ok, ok, forbidden)},
            "viewer":    {"private": (ok, forbidden, forbidden), "friends": (ok, forbidden, forbidden), "public": (ok, forbidden, forbidden)},
            "friend":    {"private": (hidden, hidden, hidden), "friends": (ok, forbidden, forbidden), "public": (ok, forbidden, forbidden)},
            "stranger":  {"private": (hidden, hidden, hidden), "friends": (hidden, hidden, hidden), "public": (ok, forbidden, forbidden)},
            "anonymous": {v: ("login", "login", "login") for v in ("private", "friends", "public")},
        }
        for role, by_visibility in expected.items():
            user = None if role == "anonymous" else getattr(self, role)
            for visibility, codes in by_visibility.items():
                with self.subTest(viewer=role, visibility=visibility):
                    self.assertEqual(self.statuses(user, self.lists[visibility]), codes)

    def test_member_keeps_access_after_unfriend(self):
        FriendRequest.objects.filter(from_user=self.owner, to_user=self.editor).delete()
        self.assertEqual(self.statuses(self.editor, self.lists["private"])[:2], (200, 200))

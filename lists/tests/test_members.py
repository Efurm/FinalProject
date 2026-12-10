from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from friends.models import FriendRequest
from lists.models import ListMembership, WatchList

User = get_user_model()


def make_list(owner, name, visibility="private"):
    watchlist = WatchList.objects.create(owner=owner, name=name, visibility=visibility)
    ListMembership.objects.create(watchlist=watchlist, user=owner, role="owner")
    return watchlist


class AddOnlyFriendsAsMembersTests(TestCase):
    """PRD story 50: owners add friends directly as editors or viewers; nobody else."""

    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.priya = User.objects.create_user(username="PriyaPatel", password="pw-12345-abc")
        cls.hana = User.objects.create_user(username="HanaSato", password="pw-12345-abc")  # not a friend
        FriendRequest.objects.create(from_user=cls.maya, to_user=cls.priya, status="accepted")
        cls.anime = make_list(cls.maya, "Anime night picks")

    def setUp(self):
        self.client.force_login(self.maya)
        self.client.raise_request_exception = False  # report crashes as 500s instead of raising

    def test_owner_adds_a_friend_with_a_role_but_not_a_stranger_and_not_twice(self):
        url = reverse("lists:add_member", args=[self.anime.pk])

        self.client.post(url, {"user": self.priya.pk, "role": "editor"})
        self.assertEqual(ListMembership.objects.get(watchlist=self.anime, user=self.priya).role, "editor")

        stranger = self.client.post(url, {"user": self.hana.pk, "role": "viewer"})
        self.assertEqual(stranger.status_code, 400)
        self.assertFalse(ListMembership.objects.filter(watchlist=self.anime, user=self.hana).exists())

        again = self.client.post(url, {"user": self.priya.pk, "role": "viewer"})
        self.assertEqual(again.status_code, 200)
        self.assertContains(again, "PriyaPatel is already a member")
        self.assertEqual(ListMembership.objects.get(watchlist=self.anime, user=self.priya).role, "editor")


class ViewersAreReadOnlyTests(TestCase):
    """PRD story 60: viewers see the list but can't change it, and it's not in their "+ List" menu."""

    @classmethod
    def setUpTestData(cls):
        from django.utils import timezone

        from catalog.models import MediaItem
        from lists.models import ListItem

        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")
        FriendRequest.objects.create(from_user=cls.maya, to_user=cls.sam, status="accepted")
        cls.anime = make_list(cls.maya, "Anime night picks")
        ListMembership.objects.create(watchlist=cls.anime, user=cls.sam, role="viewer")
        frieren = MediaItem.objects.create(media_type="tv", tmdb_id=209867, title="Frieren", last_fetched_at=timezone.now())
        MediaItem.objects.create(media_type="tv", tmdb_id=240411, title="Dan Da Dan", last_fetched_at=timezone.now())
        cls.item = ListItem.objects.create(watchlist=cls.anime, media_item=frieren, added_by=cls.maya, note="Start here")

    def setUp(self):
        self.client.force_login(self.sam)

    def test_viewer_can_view_but_every_change_is_forbidden_and_menu_excludes_list(self):
        from lists.models import ListItem

        page = self.client.get(reverse("lists:detail", args=[self.anime.pk]))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "You're a viewer (read only)")

        add = self.client.post(reverse("lists:add_item", args=[self.anime.pk]), {"media_type": "tv", "tmdb_id": "240411"})
        remove = self.client.post(reverse("lists:remove_item", args=[self.anime.pk, self.item.pk]))
        note = self.client.post(reverse("lists:edit_note", args=[self.anime.pk, self.item.pk]), {"note": "Hijacked"})
        self.assertEqual((add.status_code, remove.status_code, note.status_code), (403, 403, 403))

        self.item.refresh_from_db()
        self.assertEqual(self.item.note, "Start here")
        self.assertEqual(ListItem.objects.filter(watchlist=self.anime).count(), 1)

        menu = self.client.get(reverse("lists:add_menu", args=["tv", 240411]))
        self.assertNotContains(menu, "Anime night picks")


class MemberManagementTests(TestCase):
    """PRD stories 51 and 53: owners change roles and remove members; members can leave."""

    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.priya = User.objects.create_user(username="PriyaPatel", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")
        for friend in (cls.priya, cls.sam):
            FriendRequest.objects.create(from_user=cls.maya, to_user=friend, status="accepted")
        cls.anime = make_list(cls.maya, "Anime night picks")
        ListMembership.objects.create(watchlist=cls.anime, user=cls.priya, role="editor")
        ListMembership.objects.create(watchlist=cls.anime, user=cls.sam, role="viewer")

    def role_of(self, user):
        return ListMembership.objects.filter(watchlist=self.anime, user=user).values_list("role", flat=True).first()

    def test_owner_changes_role_and_removes_member(self):
        self.client.force_login(self.maya)
        response = self.client.post(reverse("lists:change_role", args=[self.anime.pk, self.sam.pk]), {"role": "editor"})
        self.assertContains(response, "SamOkafor is now editor")
        self.assertEqual(self.role_of(self.sam), "editor")
        self.client.post(reverse("lists:remove_member", args=[self.anime.pk, self.sam.pk]))
        self.assertIsNone(self.role_of(self.sam))

    def test_owner_cannot_be_demoted_or_removed_and_roles_are_validated(self):
        self.client.force_login(self.maya)
        self.assertEqual(self.client.post(reverse("lists:change_role", args=[self.anime.pk, self.maya.pk]), {"role": "viewer"}).status_code, 404)
        self.assertEqual(self.client.post(reverse("lists:remove_member", args=[self.anime.pk, self.maya.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("lists:change_role", args=[self.anime.pk, self.sam.pk]), {"role": "owner"}).status_code, 400)
        self.assertEqual(self.client.post(reverse("lists:add_member", args=[self.anime.pk]), {"user": self.sam.pk, "role": "owner"}).status_code, 400)

    def test_only_the_owner_manages_members(self):
        self.client.force_login(self.priya)  # an editor
        for url, data in ((reverse("lists:add_member", args=[self.anime.pk]), {"user": self.sam.pk, "role": "editor"}),
                          (reverse("lists:change_role", args=[self.anime.pk, self.sam.pk]), {"role": "editor"}),
                          (reverse("lists:remove_member", args=[self.anime.pk, self.sam.pk]), {})):
            with self.subTest(url=url):
                self.assertEqual(self.client.post(url, data).status_code, 403)
        self.assertEqual(self.role_of(self.sam), "viewer")

    def test_members_section_only_for_owner_and_offers_only_non_member_friends(self):
        leo = User.objects.create_user(username="LeoMartins", password="pw-12345-abc")
        FriendRequest.objects.create(from_user=self.maya, to_user=leo, status="accepted")
        self.client.force_login(self.maya)
        html = self.client.get(reverse("lists:detail", args=[self.anime.pk])).content.decode()
        self.assertIn('id="list-members"', html)
        self.assertIn(f'<option value="{leo.pk}">LeoMartins</option>', html)
        self.assertNotIn(f'<option value="{self.sam.pk}">SamOkafor</option>', html)
        self.client.force_login(self.priya)
        self.assertNotIn('id="list-members"', self.client.get(reverse("lists:detail", args=[self.anime.pk])).content.decode())

    def test_editor_can_leave_and_owner_cannot(self):
        self.client.force_login(self.priya)
        response = self.client.post(reverse("lists:leave", args=[self.anime.pk]), headers={"HX-Request": "true"})
        self.assertEqual(response["HX-Redirect"], reverse("lists:index"))
        self.assertIsNone(self.role_of(self.priya))
        self.assertEqual(self.client.get(reverse("lists:detail", args=[self.anime.pk])).status_code, 404)  # private now

        self.client.force_login(self.maya)
        self.assertEqual(self.client.post(reverse("lists:leave", args=[self.anime.pk])).status_code, 400)
        self.assertEqual(self.role_of(self.maya), "owner")

    def test_leave_without_htmx_redirects_and_non_member_gets_404(self):
        self.client.force_login(self.sam)
        self.assertRedirects(self.client.post(reverse("lists:leave", args=[self.anime.pk])), reverse("lists:index"))
        self.anime.visibility = "public"
        self.anime.save()
        stranger = User.objects.create_user(username="Stranger", password="pw-12345-abc")
        self.client.force_login(stranger)
        self.assertEqual(self.client.post(reverse("lists:leave", args=[self.anime.pk])).status_code, 404)

    def test_owner_sets_visibility_and_others_cannot(self):
        self.client.force_login(self.maya)
        response = self.client.post(reverse("lists:visibility", args=[self.anime.pk]), {"visibility": "friends"})
        self.assertContains(response, "Saved")
        self.anime.refresh_from_db()
        self.assertEqual(self.anime.visibility, "friends")
        self.assertEqual(self.client.post(reverse("lists:visibility", args=[self.anime.pk]), {"visibility": "everyone"}).status_code, 400)
        self.client.force_login(self.priya)
        self.assertEqual(self.client.post(reverse("lists:visibility", args=[self.anime.pk]), {"visibility": "public"}).status_code, 403)


class NotesTests(TestCase):
    """PRD stories 56-57: owners and editors write notes; everyone sees them and who added each item."""

    @classmethod
    def setUpTestData(cls):
        from django.utils import timezone

        from catalog.models import MediaItem
        from lists.models import ListItem

        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.priya = User.objects.create_user(username="PriyaPatel", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")
        cls.anime = make_list(cls.maya, "Anime night picks")
        ListMembership.objects.create(watchlist=cls.anime, user=cls.priya, role="editor")
        ListMembership.objects.create(watchlist=cls.anime, user=cls.sam, role="viewer")
        item = MediaItem.objects.create(media_type="tv", tmdb_id=1, title="Chainsaw Man", last_fetched_at=timezone.now())
        cls.item = ListItem.objects.create(watchlist=cls.anime, media_item=item, added_by=cls.priya)

    def test_editor_saves_note_and_gets_updated_row(self):
        self.client.force_login(self.priya)
        response = self.client.post(reverse("lists:edit_note", args=[self.anime.pk, self.item.pk]),
                                    {"note": "Ep 1 is a perfect hook"}, headers={"HX-Request": "true"})
        self.assertContains(response, 'value="Ep 1 is a perfect hook"')
        self.assertNotContains(response, "<html")
        self.item.refresh_from_db()
        self.assertEqual(self.item.note, "Ep 1 is a perfect hook")

    def test_long_notes_are_cut_to_200_characters(self):
        self.client.force_login(self.maya)
        self.client.post(reverse("lists:edit_note", args=[self.anime.pk, self.item.pk]), {"note": "x" * 300})
        self.item.refresh_from_db()
        self.assertEqual(len(self.item.note), 200)

    def test_viewer_sees_note_and_added_by_without_edit_controls(self):
        from lists.models import ListItem

        ListItem.objects.filter(pk=self.item.pk).update(note="Ep 1 is a perfect hook")
        self.client.force_login(self.sam)
        html = self.client.get(reverse("lists:detail", args=[self.anime.pk])).content.decode()
        self.assertIn("“Ep 1 is a perfect hook”", html)
        self.assertIn("added by PriyaPatel", html)
        self.assertNotIn("note-form", html)
        self.assertNotIn("remove_item", html)


class ListsIndexAndCardsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")
        cls.hana = User.objects.create_user(username="HanaSato", password="pw-12345-abc")
        FriendRequest.objects.create(from_user=cls.maya, to_user=cls.sam, status="accepted")
        cls.mine = make_list(cls.maya, "Comfort rewatches")
        cls.sams = make_list(cls.sam, "Prestige TV queue", visibility="public")
        ListMembership.objects.create(watchlist=cls.sams, user=cls.maya, role="viewer")
        cls.sams_private = make_list(cls.sam, "Secret list")
        cls.sams_friends = make_list(cls.sam, "Friends picks", visibility="friends")

    def section(self, html, section_id):
        import re
        return re.search(rf'<section[^>]*id="{section_id}".*?</section>', html, re.S).group(0)

    def test_index_splits_my_lists_and_shared_with_role_tags(self):
        self.client.force_login(self.maya)
        html = self.client.get(reverse("lists:index")).content.decode()
        self.assertIn("Comfort rewatches", self.section(html, "my-lists"))
        shared = self.section(html, "shared-lists")
        self.assertIn("Prestige TV queue", shared)
        self.assertIn("SamOkafor", shared)
        self.assertIn('class="tag role-viewer">Viewer', shared)
        self.assertNotIn("Comfort rewatches", shared)

    def test_dashboard_lists_card_and_expand_preview(self):
        self.client.force_login(self.maya)
        html = self.client.get(reverse("core:home")).content.decode()
        card = self.section(html, "lists-card")
        self.assertIn("Comfort rewatches", card)
        self.assertIn("Prestige TV queue", card)
        self.assertIn("You: viewer", card)
        self.assertIn(f'hx-get="{reverse("lists:detail", args=[self.sams.pk])}"', card)
        preview = self.client.get(reverse("lists:detail", args=[self.sams.pk]), headers={"HX-Request": "true"})
        self.assertNotContains(preview, "<html")
        self.assertContains(preview, "Open list")
        self.assertIn("HX-Request", preview["Vary"])

    def test_profile_shows_only_lists_the_viewer_may_see(self):
        self.client.force_login(self.maya)  # Sam's friend and a viewer on his public list
        friend_view = self.section(self.client.get("/u/SamOkafor/").content.decode(), "profile-lists")
        self.assertIn("Prestige TV queue", friend_view)
        self.assertIn("Friends picks", friend_view)
        self.assertNotIn("Secret list", friend_view)

        self.client.force_login(self.hana)  # a stranger
        stranger_view = self.section(self.client.get("/u/SamOkafor/").content.decode(), "profile-lists")
        self.assertIn("Prestige TV queue", stranger_view)
        self.assertNotIn("Friends picks", stranger_view)
        self.assertNotIn("Secret list", stranger_view)


class AddMemberRaceTests(TestCase):
    def test_simultaneous_duplicate_add_is_reported_kindly(self):
        from unittest.mock import patch

        maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        priya = User.objects.create_user(username="PriyaPatel", password="pw-12345-abc")
        FriendRequest.objects.create(from_user=maya, to_user=priya, status="accepted")
        anime = make_list(maya, "Anime night picks")
        ListMembership.objects.create(watchlist=anime, user=priya, role="editor")
        self.client.force_login(maya)
        with patch("lists.views.ListMembership.objects.filter") as mock_filter:
            mock_filter.return_value.exists.return_value = False  # pretend the pre-check missed it
            response = self.client.post(reverse("lists:add_member", args=[anime.pk]), {"user": priya.pk, "role": "viewer"})
        self.assertContains(response, "PriyaPatel is already a member")
        self.assertEqual(ListMembership.objects.get(watchlist=anime, user=priya).role, "editor")

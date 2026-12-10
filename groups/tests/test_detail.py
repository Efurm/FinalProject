import re

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalog.models import MediaItem
from friends.models import FriendRequest
from groups.models import GroupInvite, GroupMembership, WatchGroup
from lists.models import ListItem, WatchList
from tracking.models import WatchEntry

User = get_user_model()


def section(html, section_id):
    match = re.search(rf'<section[^>]*id="{section_id}".*?</section>', html, re.S)
    return match.group(0) if match else ""


class GroupPageTests(TestCase):
    """PRD stories 70-76: the group page for members only."""

    @classmethod
    def setUpTestData(cls):
        cls.maya, cls.sam, cls.priya, cls.hana = (
            User.objects.create_user(username=n, password="pw-12345-abc")
            for n in ("MayaChen", "SamOkafor", "PriyaPatel", "HanaSato")
        )
        cls.priya.activity_visibility = "only_me"
        cls.priya.save()
        for friend in (cls.sam, cls.priya):
            FriendRequest.objects.create(from_user=cls.maya, to_user=friend, status="accepted")
        cls.club = WatchGroup.objects.create(name="Friday Movie Club", description="One movie a week", created_by=cls.maya)
        for user, role in ((cls.maya, "admin"), (cls.sam, "member"), (cls.priya, "member")):
            GroupMembership.objects.create(group=cls.club, user=user, role=role)
        cls.shared = WatchList.objects.create(owner=cls.maya, name="Friday Movie Club", group=cls.club)
        now = timezone.now()
        cls.dune = MediaItem.objects.create(media_type="movie", tmdb_id=1, title="Dune: Part Two", last_fetched_at=now)
        cls.furiosa = MediaItem.objects.create(media_type="movie", tmdb_id=2, title="Furiosa", last_fetched_at=now)
        cls.secret = MediaItem.objects.create(media_type="tv", tmdb_id=3, title="Secret Show", last_fetched_at=now)
        cls.item = ListItem.objects.create(watchlist=cls.shared, media_item=cls.dune, added_by=cls.maya)
        WatchEntry.objects.create(user=cls.priya, media_item=cls.dune, status="completed")
        WatchEntry.objects.create(user=cls.priya, media_item=cls.secret, status="watching")

    def page(self, user):
        self.client.force_login(user)
        return self.client.get(reverse("groups:detail", args=[self.club.pk])).content.decode()

    def test_outsiders_get_404_everywhere(self):
        self.client.force_login(self.hana)
        for method, url in (
            ("get", reverse("groups:detail", args=[self.club.pk])),
            ("get", reverse("groups:grid", args=[self.club.pk])),
            ("post", reverse("groups:leave", args=[self.club.pk])),
            ("post", reverse("groups:remove_member", args=[self.club.pk, self.sam.pk])),
            ("post", reverse("groups:delete", args=[self.club.pk])),
            ("post", reverse("groups:invite", args=[self.club.pk])),
            ("get", reverse("lists:detail", args=[self.shared.pk])),
            ("post", reverse("lists:add_item", args=[self.shared.pk])),
        ):
            with self.subTest(method=method, url=url):
                self.assertEqual(getattr(self.client, method)(url, {"user": self.sam.pk}).status_code, 404)

    def test_page_shows_description_members_roles_shared_list_and_grid(self):
        html = self.page(self.sam)
        self.assertIn("One movie a week", html)
        members = section(html, "group-members")
        for name in ("MayaChen", "SamOkafor", "PriyaPatel"):
            self.assertIn(name, members)
        self.assertIn('class="tag role-admin">Admin', members)
        self.assertIn("Dune: Part Two", section(html, "shared-list"))
        self.assertIn("1 title", section(html, "shared-list"))
        self.assertIn('class="ggrid"', section(html, "group-grid"))

    def test_admin_sees_delete_and_remove_members_see_leave(self):
        admin = self.page(self.maya)
        self.assertIn("Delete group", admin)
        self.assertNotIn("Leave group", admin)
        self.assertIn(reverse("groups:remove_member", args=[self.club.pk, self.sam.pk]), admin)
        member = self.page(self.sam)
        self.assertIn("Leave group", member)
        self.assertNotIn("Delete group", member)
        self.assertNotIn(reverse("groups:remove_member", args=[self.club.pk, self.priya.pk]), member)

    def test_any_member_adds_and_removes_shared_titles(self):
        self.client.force_login(self.sam)
        response = self.client.post(reverse("lists:add_item", args=[self.shared.pk]), {"media_type": "movie", "tmdb_id": "2"})
        self.assertContains(response, "Added to Friday Movie Club (2 titles)")
        self.assertTrue(ListItem.objects.filter(watchlist=self.shared, media_item=self.furiosa, added_by=self.sam).exists())
        self.client.post(reverse("lists:remove_item", args=[self.shared.pk, self.item.pk]))
        self.assertFalse(ListItem.objects.filter(pk=self.item.pk).exists())

    def test_grid_shows_only_me_member_for_shared_titles_while_profile_stays_private(self):
        self.client.force_login(self.maya)
        grid = self.client.get(reverse("groups:grid", args=[self.club.pk])).content.decode()
        self.assertNotIn("<html", grid)
        self.assertIn('title="completed"', grid)  # Priya's Dune
        self.assertNotIn("Secret Show", grid)
        profile = self.client.get("/u/PriyaPatel/").content.decode()
        self.assertIn("This user's activity is private", profile)
        self.assertNotIn("Dune: Part Two", profile)

    def test_grid_reflects_a_members_own_status_change(self):
        self.client.force_login(self.sam)
        self.client.post(reverse("tracking:set_status", args=["movie", 1]), {"status": "watching"})
        self.client.force_login(self.maya)
        grid = self.client.get(reverse("groups:grid", args=[self.club.pk])).content.decode()
        self.assertIn('title="watching"', grid)

    def test_remove_member_returns_updated_member_list(self):
        self.client.force_login(self.maya)
        html = self.client.post(reverse("groups:remove_member", args=[self.club.pk, self.sam.pk])).content.decode()
        self.assertIn("Removed SamOkafor", html)
        self.assertIn('id="group-members"', html)
        self.assertNotIn(">SamOkafor</a>", html)
        self.assertEqual(self.client.post(reverse("groups:remove_member", args=[self.club.pk, self.hana.pk])).status_code, 404)

    def test_leave_and_delete_redirect_with_and_without_htmx(self):
        self.client.force_login(self.sam)
        self.assertEqual(self.client.post(reverse("groups:leave", args=[self.club.pk]), headers={"HX-Request": "true"})["HX-Redirect"], reverse("groups:index"))
        self.client.force_login(self.priya)
        self.assertRedirects(self.client.post(reverse("groups:leave", args=[self.club.pk])), reverse("groups:index"))
        self.client.force_login(self.maya)
        self.assertRedirects(self.client.post(reverse("groups:delete", args=[self.club.pk])), reverse("groups:index"))

    def test_writes_are_post_only(self):
        self.client.force_login(self.maya)
        for url in (reverse("groups:leave", args=[self.club.pk]), reverse("groups:delete", args=[self.club.pk]),
                    reverse("groups:remove_member", args=[self.club.pk, self.sam.pk])):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 405)

    def test_group_names_on_groups_page_link_to_group_page(self):
        self.client.force_login(self.sam)
        self.assertContains(self.client.get(reverse("groups:index")), f'href="{reverse("groups:detail", args=[self.club.pk])}"')


class DashboardGroupsCardTests(TestCase):
    """The dashboard Watch groups card: invites, headline, expandable grid."""

    @classmethod
    def setUpTestData(cls):
        cls.maya, cls.sam, cls.leo = (
            User.objects.create_user(username=n, password="pw-12345-abc") for n in ("MayaChen", "SamOkafor", "LeoMartins")
        )
        FriendRequest.objects.create(from_user=cls.leo, to_user=cls.maya, status="accepted")
        cls.club = WatchGroup.objects.create(name="Friday Movie Club", created_by=cls.maya)
        GroupMembership.objects.create(group=cls.club, user=cls.maya, role="admin")
        GroupMembership.objects.create(group=cls.club, user=cls.sam, role="member")
        shared = WatchList.objects.create(owner=cls.maya, name="Friday Movie Club", group=cls.club)
        now = timezone.now()
        for i, title in enumerate(("Furiosa", "The Wild Robot")):
            item = MediaItem.objects.create(media_type="movie", tmdb_id=i + 1, title=title, last_fetched_at=now)
            ListItem.objects.create(watchlist=shared, media_item=item, added_by=cls.maya)
        cls.robot = MediaItem.objects.get(title="The Wild Robot")
        cls.anime = WatchGroup.objects.create(name="Anime Sundays", created_by=cls.leo)
        GroupMembership.objects.create(group=cls.anime, user=cls.leo, role="admin")
        WatchList.objects.create(owner=cls.leo, name="Anime Sundays", group=cls.anime)
        cls.invite = GroupInvite.objects.create(group=cls.anime, invited_user=cls.maya, invited_by=cls.leo)

    def card(self):
        self.client.force_login(self.maya)
        return section(self.client.get(reverse("core:home")).content.decode(), "groups-card")

    def test_headline_counts_titles_when_nobody_watches(self):
        self.assertIn("2 titles on the shared list", self.card())

    def test_headline_names_the_most_watched_shared_title(self):
        WatchEntry.objects.create(user=self.maya, media_item=self.robot, status="watching")
        WatchEntry.objects.create(user=self.sam, media_item=self.robot, status="watching")
        self.assertIn("Now: The Wild Robot — 2 of 2 watching", self.card())

    def test_card_shows_invites_and_expands_to_grid(self):
        card = self.card()
        self.assertIn("LeoMartins", card)
        self.assertIn("Anime Sundays", card)
        self.assertIn(f'hx-get="{reverse("groups:grid", args=[self.club.pk])}"', card)

    def test_joining_from_dashboard_returns_the_card_and_badge(self):
        self.client.force_login(self.maya)
        html = self.client.post(reverse("groups:accept_invite", args=[self.invite.pk]), {"context": "dashboard"},
                                headers={"HX-Request": "true"}).content.decode()
        self.assertIn('id="groups-card"', html)
        self.assertIn("You joined Anime Sundays", html)
        self.assertIn('id="groups-badge"', html)
        self.assertTrue(GroupMembership.objects.filter(group=self.anime, user=self.maya).exists())

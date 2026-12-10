from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalog import tmdb
from catalog.models import MediaItem
from lists.models import ListItem, ListMembership, WatchList

User = get_user_model()


class CreateListTests(TestCase):
    """PRD stories 47-48: creating a list makes you its owner; duplicate names get a clear error."""

    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")

    def setUp(self):
        self.client.force_login(self.maya)
        self.client.raise_request_exception = False  # report crashes as 500s instead of raising

    def test_create_makes_owner_membership_and_duplicate_name_shows_error(self):
        self.client.post(reverse("lists:create"), {"name": "Horror Month"})
        horror = WatchList.objects.get(owner=self.maya)
        self.assertEqual(horror.name, "Horror Month")
        self.assertTrue(
            ListMembership.objects.filter(watchlist=horror, user=self.maya, role="owner").exists()
        )

        response = self.client.post(reverse("lists:create"), {"name": "horror month"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "You already have a list with that name")
        self.assertEqual(WatchList.objects.filter(owner=self.maya).count(), 1)


class AddItemTests(TestCase):
    """PRD stories 54 and 59: add a title once; adding it again is reported, not duplicated."""

    @classmethod
    def setUpTestData(cls):
        from django.utils import timezone

        from catalog.models import MediaItem

        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.horror = WatchList.objects.create(owner=cls.maya, name="Horror Month")
        ListMembership.objects.create(watchlist=cls.horror, user=cls.maya, role="owner")
        MediaItem.objects.create(media_type="movie", tmdb_id=940721, title="Godzilla Minus One",
                                 last_fetched_at=timezone.now())  # stored, so no TMDB call

    def setUp(self):
        self.client.force_login(self.maya)
        self.client.raise_request_exception = False  # report crashes as 500s instead of raising

    def test_first_add_creates_item_and_second_add_says_already_on_list(self):
        from lists.models import ListItem

        url = reverse("lists:add_item", args=[self.horror.pk])
        data = {"media_type": "movie", "tmdb_id": "940721"}

        first = self.client.post(url, data)
        item = ListItem.objects.get(watchlist=self.horror)
        self.assertEqual((item.media_item.title, item.added_by), ("Godzilla Minus One", self.maya))
        self.assertContains(first, "Added to Horror Month (1 title)")

        second = self.client.post(url, data)
        self.assertEqual(second.status_code, 200)
        self.assertContains(second, "Already on this list")
        self.assertEqual(ListItem.objects.filter(watchlist=self.horror).count(), 1)



def make_list(owner, name):
    watchlist = WatchList.objects.create(owner=owner, name=name)
    ListMembership.objects.create(watchlist=watchlist, user=owner, role="owner")
    return watchlist


def stored(tmdb_id, title, media_type="movie"):
    return MediaItem.objects.create(media_type=media_type, tmdb_id=tmdb_id, title=title, last_fetched_at=timezone.now())


class ListPagesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")
        cls.horror = make_list(cls.maya, "Horror Month")
        cls.sams = make_list(cls.sam, "Sam's picks")
        cls.godzilla = stored(940721, "Godzilla Minus One")
        cls.item = ListItem.objects.create(watchlist=cls.horror, media_item=cls.godzilla, added_by=cls.maya)

    def setUp(self):
        self.client.force_login(self.maya)

    def test_index_shows_own_lists_with_counts_only(self):
        html = self.client.get(reverse("lists:index")).content.decode()
        self.assertIn("Horror Month", html)
        self.assertIn("1 title", html)
        self.assertNotIn("Sam&#x27;s picks", html)

    def test_create_page_and_redirect_to_new_list(self):
        self.assertContains(self.client.get(reverse("lists:create")), 'name="name"')
        response = self.client.post(reverse("lists:create"), {"name": "Comfort rewatches"})
        self.assertRedirects(response, reverse("lists:detail", args=[WatchList.objects.get(name="Comfort rewatches").pk]))

    def test_detail_shows_items_with_added_by_status_and_remove(self):
        from tracking.models import WatchEntry

        WatchEntry.objects.create(user=self.maya, media_item=self.godzilla, status="planned")
        html = self.client.get(reverse("lists:detail", args=[self.horror.pk])).content.decode()
        self.assertIn("Godzilla Minus One", html)
        self.assertIn("added by MayaChen", html)
        self.assertIn('class="pill planned"', html)
        self.assertIn("1 title", html)
        self.assertIn(reverse("lists:remove_item", args=[self.horror.pk, self.item.pk]), html)

    def test_deleted_adder_shows_as_a_deleted_user(self):
        ListItem.objects.filter(pk=self.item.pk).update(added_by=None)
        self.assertContains(self.client.get(reverse("lists:detail", args=[self.horror.pk])), "added by a deleted user")

    def test_rename_keeps_unique_rule_but_allows_same_name(self):
        make_list(self.maya, "Comfort rewatches")
        url = reverse("lists:edit", args=[self.horror.pk])
        self.assertContains(self.client.post(url, {"name": "comfort REWATCHES"}), "You already have a list with that name")
        self.assertRedirects(self.client.post(url, {"name": "Horror Month"}), reverse("lists:detail", args=[self.horror.pk]))
        self.client.post(url, {"name": "Spooky Season"})
        self.horror.refresh_from_db()
        self.assertEqual(self.horror.name, "Spooky Season")

    def test_delete_redirects_to_index_through_htmx(self):
        response = self.client.post(reverse("lists:delete", args=[self.horror.pk]), headers={"HX-Request": "true"})
        self.assertEqual(response["HX-Redirect"], reverse("lists:index"))
        self.assertFalse(WatchList.objects.filter(pk=self.horror.pk).exists())
        self.assertFalse(ListItem.objects.exists())

    def test_delete_without_htmx_redirects(self):
        self.assertRedirects(self.client.post(reverse("lists:delete", args=[self.horror.pk])), reverse("lists:index"))

    def test_remove_item_returns_out_of_band_count(self):
        html = self.client.post(reverse("lists:remove_item", args=[self.horror.pk, self.item.pk]),
                                headers={"HX-Request": "true"}).content.decode()
        self.assertFalse(ListItem.objects.exists())
        self.assertIn('id="list-count" class="muted" hx-swap-oob="true">0 titles', html)

    def test_other_users_lists_are_404_for_every_action(self):
        sams_item = ListItem.objects.create(watchlist=self.sams, media_item=self.godzilla, added_by=self.sam)
        for method, url in (
            ("get", reverse("lists:detail", args=[self.sams.pk])),
            ("get", reverse("lists:edit", args=[self.sams.pk])),
            ("post", reverse("lists:edit", args=[self.sams.pk])),
            ("post", reverse("lists:delete", args=[self.sams.pk])),
            ("post", reverse("lists:add_item", args=[self.sams.pk])),
            ("post", reverse("lists:remove_item", args=[self.sams.pk, sams_item.pk])),
        ):
            with self.subTest(method=method, url=url):
                self.assertEqual(getattr(self.client, method)(url, {"name": "x", "media_type": "movie", "tmdb_id": "940721"}).status_code, 404)
        self.assertTrue(WatchList.objects.filter(pk=self.sams.pk, name="Sam's picks").exists())
        self.assertTrue(ListItem.objects.filter(pk=sams_item.pk).exists())

    def test_writes_are_post_only_and_pages_require_login(self):
        for url in (reverse("lists:delete", args=[self.horror.pk]), reverse("lists:add_item", args=[self.horror.pk]),
                    reverse("lists:remove_item", args=[self.horror.pk, self.item.pk])):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 405)
        self.client.logout()
        self.assertTrue(self.client.get(reverse("lists:index"))["Location"].startswith("/accounts/login/"))

    def test_sidebar_lists_link_is_enabled_and_active(self):
        self.assertContains(self.client.get(reverse("lists:index")), '<a href="/lists/" class="on">')


class AddMenuAndItemTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")
        cls.horror = make_list(cls.maya, "Horror Month")
        make_list(cls.sam, "Sam's picks")

    def setUp(self):
        self.client.force_login(self.maya)

    def test_menu_lists_only_own_lists(self):
        html = self.client.get(reverse("lists:add_menu", args=["movie", 940721])).content.decode()
        self.assertIn("Horror Month", html)
        self.assertNotIn("Sam", html)
        self.assertIn('"tmdb_id": "940721"', html)

    def test_menu_with_no_lists_offers_to_create_one(self):
        self.client.force_login(User.objects.create_user(username="Loner", password="pw-12345-abc"))
        self.assertContains(self.client.get(reverse("lists:add_menu", args=["tv", 1])), "You have no lists yet")

    @patch("catalog.services.tmdb.get_movie")
    def test_new_title_is_fetched_from_tmdb_when_added(self, mock_get_movie):
        mock_get_movie.return_value = {"media_type": "movie", "tmdb_id": 693134, "title": "Dune: Part Two", "year": "2024",
                                       "release_date": "2024-02-27", "poster_path": "/dune.jpg", "is_anime": False}
        self.client.post(reverse("lists:add_item", args=[self.horror.pk]), {"media_type": "movie", "tmdb_id": "693134"})
        self.assertEqual(ListItem.objects.get().media_item.title, "Dune: Part Two")

    @patch("catalog.services.tmdb.get_movie", side_effect=tmdb.TMDBUnavailable("down"))
    def test_tmdb_down_for_new_title_returns_error_and_adds_nothing(self, _get_movie):
        response = self.client.post(reverse("lists:add_item", args=[self.horror.pk]), {"media_type": "movie", "tmdb_id": "1"})
        self.assertContains(response, "Couldn&#x27;t add this title right now.")
        self.assertFalse(ListItem.objects.exists())

    def test_invalid_title_input_is_400(self):
        url = reverse("lists:add_item", args=[self.horror.pk])
        for data in ({"media_type": "person", "tmdb_id": "1"}, {"media_type": "movie", "tmdb_id": "abc"}, {}):
            with self.subTest(data=data):
                self.assertEqual(self.client.post(url, data).status_code, 400)

    def test_race_on_unique_rule_is_reported_kindly(self):
        stored(940721, "Godzilla Minus One")
        with patch("lists.views.ListItem.objects.filter") as mock_filter:
            mock_filter.return_value.exists.return_value = False  # pretend the pre-check missed it
            self.client.post(reverse("lists:add_item", args=[self.horror.pk]), {"media_type": "movie", "tmdb_id": "940721"})
            response = self.client.post(reverse("lists:add_item", args=[self.horror.pk]), {"media_type": "movie", "tmdb_id": "940721"})
        self.assertContains(response, "Already on this list")
        self.assertEqual(ListItem.objects.count(), 1)


class AddButtonPlacementTests(TestCase):
    """PRD story 54: "+ List" on search, browse, detail, My Titles and the dashboard."""

    @classmethod
    def setUpTestData(cls):
        from tracking.models import WatchEntry

        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        WatchEntry.objects.create(user=cls.maya, media_item=stored(126308, "Shōgun", "tv"), status="watching")

    def setUp(self):
        self.client.force_login(self.maya)

    def test_button_on_my_titles_and_dashboard(self):
        menu_url = reverse("lists:add_menu", args=["tv", 126308])
        for url in (reverse("tracking:my_titles"), reverse("core:home")):
            with self.subTest(page=url):
                self.assertContains(self.client.get(url), f'hx-get="{menu_url}"')

    @patch("catalog.views.tmdb.get_configuration")
    @patch("catalog.views.tmdb.search")
    @patch("catalog.views.tmdb.trending")
    @patch("catalog.views.tmdb.get_tv")
    def test_button_on_search_browse_and_detail(self, mock_get_tv, mock_trending, mock_search, _config):
        title = {"media_type": "tv", "tmdb_id": 126308, "title": "Shōgun", "year": "2024", "poster_path": None,
                 "is_anime": False}
        page = {"results": [title], "page": 1, "total_pages": 1}
        mock_search.return_value = mock_trending.return_value = page
        mock_get_tv.return_value = {**title, "release_date": "2024-02-27", "overview": "", "genres": [],
                                    "runtime": None, "number_of_seasons": 1}
        menu_url = reverse("lists:add_menu", args=["tv", 126308])
        for url in (reverse("catalog:search") + "?q=x", reverse("catalog:browse"), reverse("catalog:detail", args=["tv", 126308])):
            with self.subTest(page=url):
                self.assertContains(self.client.get(url), f'hx-get="{menu_url}"')


class ForbiddenWritesTests(TestCase):
    """Wiring for Phase 9: someone who can see a list but not edit or manage it gets 403."""

    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.horror = make_list(cls.maya, "Horror Month")
        cls.item = ListItem.objects.create(watchlist=cls.horror, media_item=stored(1, "Pearl"), added_by=cls.maya)

    def setUp(self):
        self.client.force_login(self.maya)

    @patch("lists.views.can_manage_list", return_value=False)
    def test_rename_and_delete_need_manage_permission(self, _can_manage):
        self.assertEqual(self.client.get(reverse("lists:edit", args=[self.horror.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse("lists:delete", args=[self.horror.pk])).status_code, 403)
        self.assertTrue(WatchList.objects.filter(pk=self.horror.pk).exists())

    @patch("lists.views.can_edit_list", return_value=False)
    def test_remove_needs_edit_permission_and_detail_hides_remove_button(self, _can_edit):
        url = reverse("lists:remove_item", args=[self.horror.pk, self.item.pk])
        self.assertEqual(self.client.post(url).status_code, 403)
        self.assertTrue(ListItem.objects.filter(pk=self.item.pk).exists())
        self.assertNotContains(self.client.get(reverse("lists:detail", args=[self.horror.pk])), url)

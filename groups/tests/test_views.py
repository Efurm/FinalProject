from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from groups.models import GroupMembership, WatchGroup
from lists.models import WatchList

User = get_user_model()


class CreateGroupTests(TestCase):
    """PRD stories 62, 64 and 70: creating a group makes its admin and its shared list together."""

    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")

    def setUp(self):
        self.client.force_login(self.maya)
        self.client.raise_request_exception = False  # report crashes as 500s instead of raising

    def test_create_makes_admin_and_private_shared_list_and_keeps_it_out_of_lists(self):
        self.client.post(reverse("groups:create"), {"name": "Friday Movie Club", "description": "One movie a week"})

        club = WatchGroup.objects.get(created_by=self.maya)
        self.assertEqual(club.name, "Friday Movie Club")
        admin_role = GroupMembership.objects.filter(group=club, user=self.maya).values_list("role", flat=True).first()
        self.assertEqual(admin_role, "admin")
        shared = WatchList.objects.filter(group=club).values_list("owner", "visibility", "name").first()
        self.assertEqual(shared, (self.maya.pk, "private", "Friday Movie Club"))

        duplicate = self.client.post(reverse("groups:create"), {"name": "FRIDAY movie club"})
        self.assertEqual(duplicate.status_code, 200)
        self.assertContains(duplicate, "You already have a group with that name")
        self.assertEqual(WatchGroup.objects.filter(created_by=self.maya).count(), 1)

        lists_page = self.client.get(reverse("lists:index"))
        self.assertNotContains(lists_page, "Friday Movie Club")


class MemberLimitTests(TestCase):
    """PRD story 67: at most 20 members (admin included), counting pending invites when inviting,
    and re-checked when an invite is accepted."""

    @classmethod
    def setUpTestData(cls):
        from friends.models import FriendRequest
        from groups.models import GroupInvite

        cls.admin = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.club = WatchGroup.objects.create(name="Friday Movie Club", created_by=cls.admin)
        GroupMembership.objects.create(group=cls.club, user=cls.admin, role="admin")
        friends = [User.objects.create_user(username=f"friend{i:02d}", password="pw-12345-abc") for i in range(22)]
        for friend in friends:
            FriendRequest.objects.create(from_user=cls.admin, to_user=friend, status="accepted")
        for friend in friends[:17]:  # 18 members including the admin
            GroupMembership.objects.create(group=cls.club, user=friend, role="member")
        cls.pending = [GroupInvite.objects.create(group=cls.club, invited_user=f, invited_by=cls.admin) for f in friends[17:19]]
        cls.next_friend = friends[19]

    def test_full_group_refuses_invites_and_late_acceptances(self):
        from groups.models import GroupInvite

        # 18 members + 2 pending invites = 20: no more invites.
        self.client.force_login(self.admin)
        response = self.client.post(reverse("groups:invite", args=[self.club.pk]), {"user": self.next_friend.pk})
        self.assertContains(response, "This group is full (20 members)")
        self.assertFalse(GroupInvite.objects.filter(invited_user=self.next_friend).exists())

        # Fill the group to 20 members while an older invite is still pending.
        GroupMembership.objects.create(group=self.club, user=self.pending[0].invited_user, role="member")
        GroupInvite.objects.filter(pk=self.pending[0].pk).update(status="accepted")
        GroupMembership.objects.create(group=self.club, user=self.next_friend, role="member")
        self.assertEqual(self.club.memberships.count(), 20)

        late = self.pending[1]
        self.client.force_login(late.invited_user)
        response = self.client.post(reverse("groups:accept_invite", args=[late.pk]))
        self.assertContains(response, "This group is full (20 members)")
        self.assertFalse(self.club.memberships.filter(user=late.invited_user).exists())
        self.assertEqual(self.club.memberships.count(), 20)



def make_group(admin, name="Friday Movie Club"):
    group = WatchGroup.objects.create(name=name, created_by=admin)
    GroupMembership.objects.create(group=group, user=admin, role="admin")
    WatchList.objects.create(owner=admin, name=name, visibility="private", group=group)
    return group


class InviteTests(TestCase):
    """PRD stories 65-66, 68-69: the admin invites friends; invitees join or decline."""

    @classmethod
    def setUpTestData(cls):
        from friends.models import FriendRequest

        cls.maya, cls.sam, cls.priya, cls.hana = (
            User.objects.create_user(username=n, password="pw-12345-abc")
            for n in ("MayaChen", "SamOkafor", "PriyaPatel", "HanaSato")
        )
        for friend in (cls.sam, cls.priya):
            FriendRequest.objects.create(from_user=cls.maya, to_user=friend, status="accepted")
        cls.club = make_group(cls.maya)
        GroupMembership.objects.create(group=cls.club, user=cls.priya, role="member")

    def invite(self, user):
        return self.client.post(reverse("groups:invite", args=[self.club.pk]), {"user": user.pk})

    def test_admin_invites_a_friend_and_invitee_sees_notice_and_badge(self):
        from groups.models import GroupInvite

        self.client.force_login(self.maya)
        self.assertContains(self.invite(self.sam), "Invited SamOkafor to Friday Movie Club")
        self.assertEqual(GroupInvite.objects.get(invited_user=self.sam).status, "pending")
        self.client.force_login(self.sam)
        html = self.client.get(reverse("groups:index")).content.decode()
        self.assertIn("Invite from MayaChen", html)
        self.assertIn("Group members can see your status for titles on the shared list.", html)
        for url in (reverse("core:home"), reverse("groups:index")):
            with self.subTest(page=url):
                self.assertContains(self.client.get(url), '<span class="badge" title="1 pending">1</span>')

    def test_only_admin_invites_members_get_403_outsiders_404(self):
        self.client.force_login(self.priya)  # a member
        self.assertEqual(self.invite(self.sam).status_code, 403)
        self.client.force_login(self.hana)  # not in the group
        self.assertEqual(self.invite(self.sam).status_code, 404)

    def test_non_friends_get_400_and_duplicates_get_messages(self):
        self.client.force_login(self.maya)
        self.assertEqual(self.invite(self.hana).status_code, 400)
        self.assertContains(self.invite(self.priya), "PriyaPatel is already a member")
        self.invite(self.sam)
        self.assertContains(self.invite(self.sam), "Invite already pending")

    def test_invite_box_offers_only_friends_not_in_or_invited(self):
        self.client.force_login(self.maya)
        html = self.client.get(reverse("groups:index")).content.decode()
        self.assertIn(f'<option value="{self.sam.pk}">SamOkafor</option>', html)
        self.assertNotIn(f'<option value="{self.priya.pk}">', html)
        self.invite(self.sam)
        html = self.client.get(reverse("groups:index")).content.decode()
        self.assertNotIn(f'<option value="{self.sam.pk}">', html)
        self.assertIn("All your friends are members or already invited", html)

    def test_accept_makes_member_and_decline_marks_declined(self):
        from groups.models import GroupInvite

        self.client.force_login(self.maya)
        self.invite(self.sam)
        invite = GroupInvite.objects.get(invited_user=self.sam)
        self.client.force_login(self.sam)
        response = self.client.post(reverse("groups:accept_invite", args=[invite.pk]), headers={"HX-Request": "true"})
        self.assertContains(response, "You joined Friday Movie Club")
        self.assertContains(response, 'id="groups-badge"')
        self.assertEqual(GroupMembership.objects.get(group=self.club, user=self.sam).role, "member")
        invite.refresh_from_db()
        self.assertEqual(invite.status, "accepted")

        GroupMembership.objects.filter(user=self.sam).delete()
        self.client.force_login(self.maya)
        self.invite(self.sam)
        second = GroupInvite.objects.get(invited_user=self.sam, status="pending")
        self.client.force_login(self.sam)
        self.client.post(reverse("groups:decline_invite", args=[second.pk]))
        second.refresh_from_db()
        self.assertEqual(second.status, "declined")
        self.assertFalse(GroupMembership.objects.filter(group=self.club, user=self.sam).exists())

    def test_only_invited_user_can_accept_or_decline(self):
        from groups.models import GroupInvite

        invite = GroupInvite.objects.create(group=self.club, invited_user=self.sam, invited_by=self.maya)
        for user in (self.maya, self.priya, self.hana):
            self.client.force_login(user)
            for name in ("groups:accept_invite", "groups:decline_invite"):
                with self.subTest(user=user.username, action=name):
                    self.assertEqual(self.client.post(reverse(name, args=[invite.pk])).status_code, 404)
        invite.refresh_from_db()
        self.assertEqual(invite.status, "pending")

    def test_simultaneous_duplicate_invite_is_reported_kindly(self):
        from django.db import IntegrityError

        self.client.force_login(self.maya)
        # The pre-checks pass, but another request created the same invite a moment earlier.
        with patch("groups.views.GroupInvite.objects.create", side_effect=IntegrityError):
            response = self.invite(self.sam)
        self.assertContains(response, "Invite already pending")


class GroupPagesAndAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")

    def setUp(self):
        self.client.force_login(self.maya)

    def test_create_page_and_empty_index(self):
        self.assertContains(self.client.get(reverse("groups:create")), 'name="description"')
        self.assertContains(self.client.get(reverse("groups:index")), "No groups yet")

    def test_writes_are_post_only_and_pages_require_login(self):
        group = make_group(self.maya)
        for url in (reverse("groups:invite", args=[group.pk]), reverse("groups:accept_invite", args=[1]),
                    reverse("groups:decline_invite", args=[1])):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 405)
        self.client.logout()
        self.assertTrue(self.client.get(reverse("groups:index"))["Location"].startswith("/accounts/login/"))

    def test_sidebar_groups_link_is_enabled_and_active(self):
        self.assertContains(self.client.get(reverse("groups:index")), '<a href="/groups/" class="on">')

    def test_labels(self):
        self.assertEqual(str(make_group(self.maya)), "Friday Movie Club")


class SharedListAccessTests(TestCase):
    """PRD story 70: group members can see and edit the shared list; it's managed only via the group."""

    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        cls.sam = User.objects.create_user(username="SamOkafor", password="pw-12345-abc")
        cls.hana = User.objects.create_user(username="HanaSato", password="pw-12345-abc")
        cls.club = make_group(cls.maya)
        GroupMembership.objects.create(group=cls.club, user=cls.sam, role="member")
        cls.shared = WatchList.objects.get(group=cls.club)

    def test_members_view_and_edit_outsiders_cannot_nobody_manages_it_directly(self):
        from core.permissions import can_edit_list, can_manage_list, can_view_list, visible_lists_for

        for user, view, edit in ((self.maya, True, True), (self.sam, True, True), (self.hana, False, False)):
            with self.subTest(user=user.username):
                self.assertEqual((can_view_list(user, self.shared), can_edit_list(user, self.shared)), (view, edit))
                self.assertEqual(self.shared in visible_lists_for(user), view)
                self.assertFalse(can_manage_list(user, self.shared))

    def test_shared_list_stays_out_of_lists_profiles_and_dashboard_lists_card(self):
        self.client.force_login(self.maya)
        self.assertNotContains(self.client.get(reverse("lists:index")), "Friday Movie Club")
        # Phase 11: the "+ List" menu offers group shared lists to members, marked as group lists.
        self.assertContains(self.client.get(reverse("lists:add_menu", args=["movie", 1])),
                            '◉ Friday Movie Club <span class="faint small">group</span>')
        self.assertNotIn('id="profile-lists"', self.client.get("/u/MayaChen/").content.decode())
        import re
        dashboard = self.client.get(reverse("core:home")).content.decode()
        lists_card = re.search(r'<section[^>]*id="lists-card".*?</section>', dashboard, re.S).group(0)
        self.assertNotIn("Friday Movie Club", lists_card)

    def test_shared_list_page_has_no_rename_or_delete(self):
        self.client.force_login(self.maya)
        html = self.client.get(reverse("lists:detail", args=[self.shared.pk])).content.decode()
        self.assertNotIn(reverse("lists:delete", args=[self.shared.pk]), html)
        self.assertEqual(self.client.post(reverse("lists:delete", args=[self.shared.pk])).status_code, 403)

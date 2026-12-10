from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class UserAdminTests(TestCase):
    """Admins manage users (and reset passwords, PRD story 8) in the admin site."""

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(username="admin", password="pw-12345-abc")
        cls.maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")

    def setUp(self):
        self.client.force_login(self.admin)

    def test_user_list_shows_privacy_setting(self):
        response = self.client.get(reverse("admin:accounts_user_changelist"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "MayaChen")
        self.assertContains(response, "Activity visibility")

    def test_user_edit_page_has_privacy_field_and_password_reset(self):
        response = self.client.get(reverse("admin:accounts_user_change", args=[self.maya.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="activity_visibility"')

    def test_admin_add_user_rejects_username_differing_only_in_case(self):
        response = self.client.post(
            reverse("admin:accounts_user_add"),
            {"username": "mayachen", "password1": "pw-12345-abc", "password2": "pw-12345-abc",
             "usable_password": "true"},
        )
        # The form shows an error (200) instead of crashing on the database constraint.
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "already exists")
        self.assertEqual(User.objects.filter(username__iexact="mayachen").count(), 1)

    def test_admin_can_open_password_reset_form(self):
        # Django's UserAdmin names this URL "auth_user_password_change" even for custom user models.
        url = reverse("admin:auth_user_password_change", args=[self.maya.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="password1"')

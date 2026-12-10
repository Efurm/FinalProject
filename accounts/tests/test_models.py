from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.db.migrations.loader import MigrationLoader
from django.test import TestCase

User = get_user_model()


class CustomUserModelSetupTests(TestCase):
    """Phase 0 acceptance: the custom user model exists from the first migration."""

    def test_auth_user_model_is_accounts_user(self):
        self.assertEqual(settings.AUTH_USER_MODEL, "accounts.User")
        self.assertEqual(User._meta.label, "accounts.User")

    def test_accounts_initial_migration_has_no_dependencies_on_other_apps(self):
        # 0001_initial must be applicable before anything else that references users.
        loader = MigrationLoader(None)
        migration = loader.get_migration("accounts", "0001_initial")
        other_apps = {app for app, _ in migration.dependencies} - {"auth"}
        self.assertEqual(other_apps, set())

    def test_privacy_defaults_to_friends(self):
        user = User.objects.create_user(username="sam", password="pw-12345-abc")
        self.assertEqual(user.activity_visibility, User.ActivityVisibility.FRIENDS)

    def test_username_keeps_original_capitals(self):
        user = User.objects.create_user(username="MayaChen", password="pw-12345-abc")
        user.refresh_from_db()
        self.assertEqual(user.username, "MayaChen")


class UsernameCaseInsensitiveUniquenessTests(TestCase):
    """PRD story 2: usernames that differ only in capitals can't both exist."""

    def test_database_rejects_username_differing_only_in_case(self):
        User.objects.create_user(username="MayaChen", password="pw-12345-abc")

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                User.objects.create_user(username="mayachen", password="pw-12345-abc")


class UsernameLookupIgnoresCaseTests(TestCase):
    """PRD story 4 groundwork: the manager finds users regardless of capitals.

    Django's login backend looks users up with get_by_natural_key, so this
    is what lets "mayachen" log in as "MayaChen" (wired up in Phase 1).
    """

    def test_get_by_natural_key_ignores_capitals(self):
        maya = User.objects.create_user(username="MayaChen", password="pw-12345-abc")

        try:
            found = User.objects.get_by_natural_key("MAYACHEN")
        except User.DoesNotExist:
            found = None

        self.assertEqual(found, maya)

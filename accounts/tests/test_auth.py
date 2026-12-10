from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

User = get_user_model()

PASSWORD = "Watch-party-2026!"


class LoginIgnoresCapitalsTests(TestCase):
    """PRD story 4: typing the username with different capitals still logs in."""

    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password=PASSWORD)

    def test_login_with_different_capitals_logs_in_as_existing_user(self):
        self.client.post(
            reverse("accounts:login"),
            {"username": "mayachen", "password": PASSWORD},
        )

        self.assertEqual(self.client.session.get("_auth_user_id"), str(self.maya.pk))


class SignUpRejectsLookalikeUsernameTests(TestCase):
    """PRD story 2: a username differing only in capitals is refused with a clear message."""

    @classmethod
    def setUpTestData(cls):
        User.objects.create_user(username="MayaChen", password=PASSWORD)

    def test_signup_with_lookalike_username_shows_taken_and_creates_no_user(self):
        response = self.client.post(
            reverse("accounts:signup"),
            {"username": "mayachen", "password1": PASSWORD, "password2": PASSWORD},
        )

        self.assertContains(response, "That username is taken")
        self.assertEqual(User.objects.filter(username__iexact="mayachen").count(), 1)


@override_settings(ROOT_URLCONF="accounts.tests.urls_login_required")
class LoginRequiredByDefaultTests(TestCase):
    """PRD stories 6 and 7: every page requires login unless explicitly public."""

    def test_ordinary_page_redirects_anonymous_users_to_login_and_public_pages_stay_open(self):
        response = self.client.get("/test-protected/")
        self.assertRedirects(
            response, "/accounts/login/?next=/test-protected/", fetch_redirect_response=False
        )

        for path in ("/", "/about/", "/accounts/signup/", "/accounts/login/"):
            with self.subTest(public_page=path):
                self.assertEqual(self.client.get(path).status_code, 200)


class SignUpTests(TestCase):
    """PRD stories 1 and 2: sign up with a username and password only."""

    def test_valid_signup_creates_user_logs_in_and_redirects_home(self):
        response = self.client.post(
            reverse("accounts:signup"),
            {"username": "PriyaPatel", "password1": PASSWORD, "password2": PASSWORD},
        )

        self.assertRedirects(response, reverse("core:home"))
        priya = User.objects.get(username="PriyaPatel")
        self.assertEqual(self.client.session.get("_auth_user_id"), str(priya.pk))

    def test_exact_duplicate_username_shows_taken(self):
        User.objects.create_user(username="MayaChen", password=PASSWORD)
        response = self.client.post(
            reverse("accounts:signup"),
            {"username": "MayaChen", "password1": PASSWORD, "password2": PASSWORD},
        )
        self.assertContains(response, "That username is taken")
        self.assertEqual(User.objects.count(), 1)

    def test_mismatched_passwords_show_error_and_create_no_user(self):
        response = self.client.post(
            reverse("accounts:signup"),
            {"username": "sam", "password1": PASSWORD, "password2": PASSWORD + "x"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].has_error("password2"))
        self.assertFalse(User.objects.filter(username="sam").exists())

    def test_weak_password_shows_error_and_creates_no_user(self):
        response = self.client.post(
            reverse("accounts:signup"),
            {"username": "sam", "password1": "123", "password2": "123"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].has_error("password2"))
        self.assertFalse(User.objects.filter(username="sam").exists())

    def test_signup_form_asks_only_for_username_and_two_passwords(self):
        response = self.client.get(reverse("accounts:signup"))
        self.assertEqual(list(response.context["form"].fields), ["username", "password1", "password2"])
        self.assertNotContains(response, 'name="email"')


class LoginTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User.objects.create_user(username="MayaChen", password=PASSWORD)

    def test_wrong_password_does_not_log_in(self):
        response = self.client.post(
            reverse("accounts:login"), {"username": "MayaChen", "password": "wrong-password"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_redirects_home_by_default(self):
        response = self.client.post(
            reverse("accounts:login"), {"username": "MayaChen", "password": PASSWORD}
        )
        self.assertRedirects(response, reverse("core:home"))


class LogoutTests(TestCase):
    """PRD story 5: logout works only by POST."""

    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password=PASSWORD)

    def setUp(self):
        self.client.force_login(self.maya)

    def test_post_logout_ends_session_and_redirects_home(self):
        response = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(response, reverse("core:home"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_get_logout_is_not_allowed(self):
        response = self.client.get(reverse("accounts:logout"))
        self.assertEqual(response.status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)


class AccountAreaDisplayTests(TestCase):
    """PRD story 3: the username displays with its original capitals."""

    @classmethod
    def setUpTestData(cls):
        cls.maya = User.objects.create_user(username="MayaChen", password=PASSWORD)

    def test_logged_in_sidebar_shows_username_capitals_and_post_logout_form(self):
        self.client.force_login(self.maya)
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, '<b class="account-name">MayaChen</b>', html=False)
        self.assertContains(response, "Welcome back, MayaChen")
        self.assertRegex(
            response.content.decode(),
            r'<form method="post" action="/accounts/logout/">',
        )

    def test_logged_out_sidebar_shows_signup_and_login_links(self):
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, 'href="/accounts/signup/"')
        self.assertContains(response, 'href="/accounts/login/"')
        self.assertNotContains(response, "Welcome back")

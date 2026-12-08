from io import StringIO

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from django.urls import reverse


class DashboardViewTests(SimpleTestCase):
    """Verify dashboard page routing, template rendering, and static asset references."""

    def test_index_renders_with_static_and_login_url(self):
        response = self.client.get(reverse("dashboard:index"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "dashboard/index.html")
        self.assertContains(response, "/static/dashboard/assets/hero-bg.jpg")
        self.assertContains(response, "/static/dashboard/assets/logo-icon.png")
        self.assertContains(response, f'href="{reverse("dashboard:login")}"')

    def test_login_renders_with_static_and_index_url(self):
        response = self.client.get(reverse("dashboard:login"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "dashboard/login.html")
        self.assertContains(
            response, "/static/dashboard/assets/large-silab.aio-24819-og2ao1.mp4"
        )
        self.assertContains(response, "/static/dashboard/assets/icon-mail.svg")
        self.assertContains(response, f'href="{reverse("dashboard:index")}"')

    def test_referenced_static_assets_exist(self):
        assets = [
            "dashboard/assets/logo-icon.png",
            "dashboard/assets/hero-bg.jpg",
            "dashboard/assets/large-silab.aio-24819-og2ao1.mp4",
            "dashboard/assets/icon-mail.svg",
            "dashboard/assets/icon-lock.svg",
            "dashboard/assets/icon-eye.svg",
            "dashboard/assets/icon-signin.svg",
            "dashboard/assets/icon-sso.svg",
            "dashboard/assets/tokens.css",
        ]
        for asset in assets:
            with self.subTest(asset=asset):
                self.assertIsNotNone(finders.find(asset))


class DashboardAuthTests(TestCase):
    """Verify SQLite user seeding, login/logout flows, session expiry, and dashboard protection."""

    def setUp(self):
        call_command("seed_admin", stdout=StringIO())

    def test_seed_admin_is_idempotent(self):
        User = get_user_model()
        call_command("seed_admin", stdout=StringIO())
        users = User.objects.filter(username="admin")
        self.assertEqual(users.count(), 1)
        admin = users.first()
        self.assertEqual(admin.email, "admin@siklab.aio")
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertTrue(admin.check_password("admin"))

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard:home"))
        expected_url = f'{reverse("dashboard:login")}?next={reverse("dashboard:home")}'
        self.assertRedirects(response, expected_url)

    def test_login_with_username_redirects_to_dashboard(self):
        response = self.client.post(
            reverse("dashboard:login"),
            {"operator_id": "admin", "passcode": "admin"},
        )
        self.assertRedirects(response, reverse("dashboard:home"))
        self.assertTrue(self.client.session.get_expire_at_browser_close())

    def test_login_with_email_case_insensitive_redirects_to_dashboard(self):
        response = self.client.post(
            reverse("dashboard:login"),
            {"operator_id": "ADMIN@SIKLAB.AIO", "passcode": "admin", "remember": "on"},
        )
        self.assertRedirects(response, reverse("dashboard:home"))
        self.assertFalse(self.client.session.get_expire_at_browser_close())

    def test_login_with_invalid_credentials_shows_error(self):
        response = self.client.post(
            reverse("dashboard:login"),
            {"operator_id": "admin", "passcode": "wrongpass"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "dashboard/login.html")
        self.assertContains(response, "Invalid Operator ID/Email or passcode.")
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_login_with_missing_fields_shows_error(self):
        response = self.client.post(
            reverse("dashboard:login"),
            {"operator_id": "", "passcode": ""},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response, "Please enter both your Operator ID/Email and Passcode."
        )

    def test_authenticated_dashboard_renders_user_and_logout(self):
        self.client.login(username="admin", password="admin")
        response = self.client.get(reverse("dashboard:home"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "dashboard/dashboard.html")
        self.assertContains(response, "Welcome, admin")
        self.assertContains(response, f'action="{reverse("dashboard:logout")}"')

    def test_authenticated_user_visiting_login_redirects_to_dashboard(self):
        self.client.login(username="admin", password="admin")
        response = self.client.get(reverse("dashboard:login"))
        self.assertRedirects(response, reverse("dashboard:home"))

    def test_login_respects_safe_next_parameter_and_ignores_external_next(self):
        safe_response = self.client.post(
            reverse("dashboard:login"),
            {
                "operator_id": "admin",
                "passcode": "admin",
                "next": reverse("dashboard:index"),
            },
        )
        self.assertRedirects(safe_response, reverse("dashboard:index"))
        self.client.logout()

        unsafe_response = self.client.post(
            reverse("dashboard:login"),
            {
                "operator_id": "admin",
                "passcode": "admin",
                "next": "https://evil.example.com/phish",
            },
        )
        self.assertRedirects(unsafe_response, reverse("dashboard:home"))

    def test_logout_post_signs_out_and_redirects_to_login(self):
        self.client.login(username="admin", password="admin")
        response = self.client.post(reverse("dashboard:logout"))
        self.assertRedirects(response, reverse("dashboard:login"))

        follow_up = self.client.get(reverse("dashboard:home"))
        self.assertEqual(follow_up.status_code, 302)

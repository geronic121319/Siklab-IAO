from django.contrib.staticfiles import finders
from django.test import SimpleTestCase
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

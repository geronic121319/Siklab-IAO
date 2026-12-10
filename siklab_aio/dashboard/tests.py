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
        self.assertContains(response, "/static/dashboard/assets/tokens.css")
        self.assertContains(response, f'href="{reverse("dashboard:login")}"')
        # #4, #5, #8 checks
        self.assertContains(response, '<meta name="color-scheme" content="dark">')
        self.assertContains(response, '<meta name="text-scale" content="scale">')
        self.assertContains(response, 'type="image/png"')
        self.assertContains(response, 'rel="preload" as="image"')
        self.assertContains(response, 'class="skip-link" href="#main-content"')
        self.assertContains(response, '<main id="main-content"')
        self.assertContains(response, '<dialog class="search-dialog" id="search-dialog"')
        self.assertContains(response, '<search>')

    def test_login_renders_with_static_and_index_url(self):
        response = self.client.get(reverse("dashboard:login"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "dashboard/login.html")
        self.assertContains(
            response, "/static/dashboard/assets/large-silab.aio-24819-og2ao1.mp4"
        )
        self.assertContains(response, "/static/dashboard/assets/icon-mail.svg")
        self.assertContains(response, "/static/dashboard/assets/tokens.css")
        self.assertContains(response, f'href="{reverse("dashboard:index")}"')
        # #4, #6, #7 checks
        self.assertContains(response, '<meta name="color-scheme" content="dark">')
        self.assertContains(response, '<meta name="text-scale" content="scale">')
        self.assertContains(response, 'type="image/png"')
        self.assertContains(response, 'id="video-toggle"')
        self.assertContains(response, 'poster="/static/dashboard/assets/hero-bg.jpg"')
        self.assertContains(response, '<h1 class="card-title" id="login-heading">')
        self.assertContains(response, 'method="POST"')
        self.assertContains(response, 'type="text"')
        self.assertContains(response, 'spellcheck="false"')
        self.assertContains(response, 'enterkeyhint="next"')
        self.assertContains(response, 'enterkeyhint="done"')
        self.assertContains(response, 'aria-describedby="passcode-visibility-warning"')
        self.assertContains(response, '<button type="button" class="forgot-link"')
        self.assertNotContains(response, 'role="separator"')
        self.assertNotContains(response, 'mobile-auth-header')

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

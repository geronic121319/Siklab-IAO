import json
from io import StringIO
from unittest.mock import MagicMock, patch
from urllib.error import URLError

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .models import CameraSensor, DispatchEvent, FireUnit, Incident
from .routing import clear_route_cache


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
            "dashboard/assets/icon-station.svg",
            "dashboard/assets/icon-dispatch.svg",
            "dashboard/assets/icon-map-grid.svg",
            "dashboard/assets/icon-send-route.svg",
            "dashboard/assets/icon-nav-map.svg",
            "dashboard/assets/icon-step-straight.svg",
            "dashboard/assets/icon-step-right.svg",
            "dashboard/assets/icon-step-stage.svg",
            "dashboard/vendor/leaflet/leaflet.css",
            "dashboard/vendor/leaflet/leaflet.js",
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
        self.assertContains(response, "Dispatch Overview")
        self.assertContains(response, "(admin)")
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


class DashboardOperationsTests(TestCase):
    """Verify SQLite dashboard data seeding, route map, dispatch persistence, sensors, and units."""

    def setUp(self):
        call_command("seed_admin", stdout=StringIO())
        call_command("seed_dashboard", stdout=StringIO())
        self.client.login(username="admin", password="admin")

    def test_seed_dashboard_is_idempotent(self):
        call_command("seed_dashboard", stdout=StringIO())
        self.assertEqual(Incident.objects.count(), 3)
        self.assertEqual(FireUnit.objects.count(), 12)
        self.assertEqual(CameraSensor.objects.count(), 6)

    def test_dashboard_overview_renders_seeded_incidents_and_kpis(self):
        response = self.client.get(reverse("dashboard:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Active CCTV Alerts")
        self.assertContains(response, "Trucks Needed (AI)")
        self.assertContains(response, "12 IN FLEET")
        self.assertContains(response, "INC-409")
        self.assertContains(response, "INC-411")
        self.assertContains(response, "INC-412")
        self.assertContains(response, "AI Dispatch &amp; Route Plan")

    def test_route_access_map_defaults_to_inc_411_and_loads_specific_code(self):
        default_resp = self.client.get(reverse("dashboard:routes"))
        self.assertEqual(default_resp.status_code, 200)
        self.assertTemplateUsed(default_resp, "dashboard/route_map.html")
        self.assertContains(default_resp, "INC-411 · CRITICAL")
        self.assertContains(default_resp, "Morada St. Alley, Brgy. 7 Poblacion, Lipa")
        self.assertContains(default_resp, "Bypass via CM Recto Ave &amp; Gen. Luna St.")
        self.assertContains(default_resp, "Truck Clearance")
        self.assertContains(default_resp, "Turn-by-Turn")

        specific_resp = self.client.get(
            reverse("dashboard:route_detail", kwargs={"code": "INC-409"})
        )
        self.assertEqual(specific_resp.status_code, 200)
        self.assertContains(specific_resp, "INC-409 · HIGH SEVERITY")
        self.assertContains(specific_resp, "Ayala Hwy, Brgy. Marawoy (Near SM City Lipa)")

    def test_dispatch_incident_persists_units_and_event_in_sqlite(self):
        response = self.client.post(
            reverse("dashboard:dispatch_incident", kwargs={"code": "INC-409"})
        )
        self.assertRedirects(response, reverse("dashboard:home"))

        incident = Incident.objects.get(code="INC-409")
        self.assertEqual(incident.trucks_dispatched, 3)
        self.assertEqual(incident.status, Incident.STATUS_DISPATCHED)
        self.assertEqual(incident.assigned_units.count(), 3)
        self.assertEqual(
            FireUnit.objects.filter(status=FireUnit.STATUS_AVAILABLE).count(), 9
        )
        self.assertEqual(
            DispatchEvent.objects.filter(
                incident=incident, action=DispatchEvent.ACTION_DISPATCH
            ).count(),
            1,
        )

    def test_send_route_to_trucks_persists_reroute_and_en_route_units(self):
        response = self.client.post(
            reverse("dashboard:send_route", kwargs={"code": "INC-411"}),
            {"route_mode": "bypass"},
        )
        self.assertRedirects(
            response, reverse("dashboard:route_detail", kwargs={"code": "INC-411"})
        )

        incident = Incident.objects.get(code="INC-411")
        self.assertTrue(incident.route_sent_to_trucks)
        self.assertIsNotNone(incident.route_sent_at)
        self.assertEqual(incident.status, Incident.STATUS_REROUTED)
        self.assertEqual(incident.trucks_dispatched, 2)
        self.assertEqual(
            incident.assigned_units.filter(status=FireUnit.STATUS_EN_ROUTE).count(), 2
        )
        self.assertEqual(
            DispatchEvent.objects.filter(
                incident=incident,
                action=DispatchEvent.ACTION_SEND_ROUTE,
                route_mode="bypass",
            ).count(),
            1,
        )

    def test_sensors_and_units_pages_and_unit_release(self):
        sensors_resp = self.client.get(reverse("dashboard:sensors"))
        self.assertEqual(sensors_resp.status_code, 200)
        self.assertContains(sensors_resp, "CCTV-14")
        self.assertContains(sensors_resp, "CCTV-09")

        self.client.post(
            reverse("dashboard:dispatch_incident", kwargs={"code": "INC-412"})
        )
        units_resp = self.client.get(reverse("dashboard:units"))
        self.assertEqual(units_resp.status_code, 200)
        self.assertContains(units_resp, "ENGINE-01")
        self.assertContains(units_resp, "Recall Unit")

        deployed_unit = FireUnit.objects.filter(status=FireUnit.STATUS_DISPATCHED).first()
        self.assertIsNotNone(deployed_unit)
        release_resp = self.client.post(
            reverse("dashboard:release_unit", kwargs={"unit_id": deployed_unit.id})
        )
        self.assertRedirects(release_resp, reverse("dashboard:units"))
        deployed_unit.refresh_from_db()
        self.assertEqual(deployed_unit.status, FireUnit.STATUS_AVAILABLE)
        self.assertIsNone(deployed_unit.assigned_incident)


class OsrmLiveRoutingTests(TestCase):
    """Verify OSRM live route endpoint parsing, auth protection, and offline fallback."""

    def setUp(self):
        clear_route_cache()
        call_command("seed_admin", stdout=StringIO())
        call_command("seed_dashboard", stdout=StringIO())

    def tearDown(self):
        clear_route_cache()

    def test_live_route_api_requires_login(self):
        resp = self.client.get(
            reverse("dashboard:live_route_api", kwargs={"code": "INC-411"})
        )
        self.assertEqual(resp.status_code, 302)
        self.assertIn(reverse("dashboard:login"), resp["Location"])

    @patch("dashboard.routing.urlopen")
    def test_live_route_api_parses_osrm_geojson_and_steps(self, mock_urlopen):
        self.client.login(username="admin", password="admin")
        sample_osrm = {
            "code": "Ok",
            "routes": [
                {
                    "distance": 1240.0,
                    "duration": 145.0,
                    "geometry": {
                        "type": "LineString",
                        "coordinates": [
                            [121.1585, 13.9375],
                            [121.1636, 13.9424],
                            [121.1686, 13.9476],
                        ],
                    },
                    "legs": [
                        {
                            "steps": [
                                {
                                    "distance": 420.0,
                                    "name": "J.P. Laurel Hwy",
                                    "maneuver": {"type": "depart"},
                                },
                                {
                                    "distance": 820.0,
                                    "name": "Pine Ridge Alley",
                                    "maneuver": {"type": "arrive"},
                                },
                            ]
                        }
                    ],
                },
                {
                    "distance": 1820.0,
                    "duration": 205.0,
                    "geometry": {
                        "type": "LineString",
                        "coordinates": [
                            [121.1585, 13.9375],
                            [121.1599, 13.9455],
                            [121.1686, 13.9476],
                        ],
                    },
                    "legs": [
                        {
                            "steps": [
                                {
                                    "distance": 500.0,
                                    "name": "Pres. Jose P. Laurel Hwy",
                                    "maneuver": {"type": "depart"},
                                },
                                {
                                    "distance": 1020.0,
                                    "name": "CM Recto Ave",
                                    "maneuver": {"type": "turn", "modifier": "right"},
                                },
                                {
                                    "distance": 300.0,
                                    "name": "Pine Ridge East",
                                    "maneuver": {"type": "arrive"},
                                },
                            ]
                        }
                    ],
                },
            ],
        }
        mock_cm = MagicMock()
        mock_cm.__enter__.return_value.read.return_value = json.dumps(
            sample_osrm
        ).encode("utf-8")
        mock_urlopen.return_value = mock_cm

        resp = self.client.get(
            reverse("dashboard:live_route_api", kwargs={"code": "INC-411"})
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["source"], "OSRM_LIVE")
        self.assertEqual(data["code"], "INC-411")
        # Blocked INC-411 uses alternative route as bypass and converts [lng, lat] -> [lat, lng]
        self.assertEqual(data["bypass"]["distance_km"], 1.82)
        self.assertEqual(data["bypass"]["eta"], "03m 25s")
        self.assertEqual(data["bypass"]["polyline"][0], [13.9375, 121.1585])
        self.assertEqual(len(data["bypass"]["steps"]), 3)
        self.assertEqual(data["direct"]["distance_km"], 1.24)

    @patch("dashboard.routing.urlopen", side_effect=URLError("offline"))
    def test_live_route_api_falls_back_gracefully_when_offline(self, _mock_urlopen):
        self.client.login(username="admin", password="admin")
        resp = self.client.get(
            reverse("dashboard:live_route_api", kwargs={"code": "INC-411"})
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["source"], "OFFLINE_FALLBACK")
        self.assertEqual(data["bypass"]["eta"], "03m 20s")
        self.assertGreaterEqual(len(data["bypass"]["polyline"]), 2)

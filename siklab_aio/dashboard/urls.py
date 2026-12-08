from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.index, name="index"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("dashboard/", views.dashboard_home, name="home"),
    path("dashboard/routes/", views.route_access_map, name="routes"),
    path("dashboard/routes/<str:code>/", views.route_access_map, name="route_detail"),
    path(
        "dashboard/api/routes/<str:code>/",
        views.live_route_api,
        name="live_route_api",
    ),
    path(
        "dashboard/incidents/<str:code>/dispatch/",
        views.dispatch_incident,
        name="dispatch_incident",
    ),
    path(
        "dashboard/incidents/<str:code>/send-route/",
        views.send_route_to_trucks,
        name="send_route",
    ),
    path("dashboard/sensors/", views.sensors_view, name="sensors"),
    path("dashboard/units/", views.units_view, name="units"),
    path(
        "dashboard/units/<int:unit_id>/release/",
        views.release_unit,
        name="release_unit",
    ),
]

from django.contrib import admin

from .models import CameraSensor, DispatchEvent, FireUnit, Incident


@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "short_location",
        "severity",
        "ml_confidence",
        "trucks_needed",
        "trucks_dispatched",
        "route_accessible",
        "status",
        "route_sent_to_trucks",
    )
    list_filter = ("severity", "route_accessible", "status")
    search_fields = ("code", "location_name", "camera_id")


@admin.register(FireUnit)
class FireUnitAdmin(admin.ModelAdmin):
    list_display = (
        "callsign",
        "unit_type",
        "station_name",
        "status",
        "assigned_incident",
        "water_capacity_l",
    )
    list_filter = ("status", "unit_type", "station_name")
    search_fields = ("callsign",)


@admin.register(CameraSensor)
class CameraSensorAdmin(admin.ModelAdmin):
    list_display = (
        "sensor_id",
        "zone_name",
        "status",
        "confidence_pct",
        "latency_s",
        "linked_incident",
    )
    list_filter = ("status", "sector_grid")
    search_fields = ("sensor_id", "zone_name")


@admin.register(DispatchEvent)
class DispatchEventAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "incident",
        "action",
        "operator",
        "trucks_count",
        "route_mode",
    )
    list_filter = ("action", "route_mode")

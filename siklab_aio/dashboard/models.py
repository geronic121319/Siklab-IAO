from django.conf import settings
from django.db import models


class Incident(models.Model):
    """Fire incident detected by CCTV/ML and tracked in SQLite for dispatch."""

    SEVERITY_CRITICAL = "CRITICAL"
    SEVERITY_HIGH = "HIGH"
    SEVERITY_MODERATE = "MODERATE"
    SEVERITY_LOW = "LOW"
    SEVERITY_CHOICES = [
        (SEVERITY_CRITICAL, "Critical"),
        (SEVERITY_HIGH, "High"),
        (SEVERITY_MODERATE, "Moderate"),
        (SEVERITY_LOW, "Low"),
    ]

    STATUS_ACTIVE = "ACTIVE"
    STATUS_DISPATCHED = "DISPATCHED"
    STATUS_REROUTED = "REROUTED"
    STATUS_RESOLVED = "RESOLVED"
    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_DISPATCHED, "Dispatched"),
        (STATUS_REROUTED, "Rerouted"),
        (STATUS_RESOLVED, "Resolved"),
    ]

    code = models.CharField(max_length=20, unique=True)
    location_name = models.CharField(max_length=120)
    short_location = models.CharField(max_length=80)
    sector_label = models.CharField(max_length=80, default="NORTH METRO · GRID A-4")
    severity = models.CharField(
        max_length=16, choices=SEVERITY_CHOICES, default=SEVERITY_HIGH
    )
    severity_label = models.CharField(max_length=40, default="HIGH SEVERITY")
    ml_confidence = models.FloatField(default=98.4)
    triage_latency_s = models.FloatField(default=1.4)
    camera_id = models.CharField(max_length=40)
    trucks_needed = models.PositiveSmallIntegerField(default=1)
    trucks_dispatched = models.PositiveSmallIntegerField(default=0)
    route_accessible = models.BooleanField(default=True)
    lane_width_m = models.FloatField(default=4.5)
    route_summary = models.CharField(max_length=140)
    status = models.CharField(
        max_length=16, choices=STATUS_CHOICES, default=STATUS_ACTIVE
    )
    latitude = models.FloatField()
    longitude = models.FloatField()

    # Route & truck clearance fields (Route & Access Map screen)
    bypass_route_name = models.CharField(max_length=120)
    bypass_eta = models.CharField(max_length=32, default="03m 20s")
    bypass_distance_km = models.FloatField(default=1.8)
    bypass_min_lane_m = models.FloatField(default=4.8)
    bridge_load_limit_t = models.PositiveSmallIntegerField(default=32)
    truck_weight_t = models.PositiveSmallIntegerField(default=24)
    overhead_clearance_m = models.FloatField(default=5.2)
    hydrant_info = models.CharField(max_length=120, default="Hydrant #19 within 35m")
    direct_route_eta = models.CharField(max_length=32, default="02m 45s")
    direct_route_distance_km = models.FloatField(default=1.1)
    direct_route_blocker = models.CharField(
        max_length=160,
        default="Narrow 2.4m lane clearance (Req 3.5m) — fire apparatus blocked",
    )
    route_sent_to_trucks = models.BooleanField(default=False)
    route_sent_at = models.DateTimeField(null=True, blank=True)
    bypass_polyline_json = models.JSONField(default=list, blank=True)
    direct_polyline_json = models.JSONField(default=list, blank=True)
    turn_steps_json = models.JSONField(default=list, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} · {self.short_location}"

    @property
    def is_high_severity(self):
        return self.severity in {self.SEVERITY_CRITICAL, self.SEVERITY_HIGH}

    @property
    def truck_word(self):
        return "TRUCK" if self.trucks_needed == 1 else "TRUCKS"

    @property
    def fire_truck_label(self):
        noun = "Fire Truck" if self.trucks_needed == 1 else "Fire Trucks"
        return f"{self.trucks_needed} {noun}"


class FireUnit(models.Model):
    """Fire apparatus unit in the Station 04 fleet."""

    STATUS_AVAILABLE = "AVAILABLE"
    STATUS_DISPATCHED = "DISPATCHED"
    STATUS_EN_ROUTE = "EN_ROUTE"
    STATUS_MAINTENANCE = "MAINTENANCE"
    STATUS_CHOICES = [
        (STATUS_AVAILABLE, "Available"),
        (STATUS_DISPATCHED, "Dispatched"),
        (STATUS_EN_ROUTE, "En Route"),
        (STATUS_MAINTENANCE, "Maintenance"),
    ]

    callsign = models.CharField(max_length=32, unique=True)
    unit_type = models.CharField(max_length=40, default="Pumper")
    station_name = models.CharField(max_length=60, default="Station 04")
    status = models.CharField(
        max_length=16, choices=STATUS_CHOICES, default=STATUS_AVAILABLE
    )
    assigned_incident = models.ForeignKey(
        Incident,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="assigned_units",
    )
    water_capacity_l = models.PositiveIntegerField(default=4000)
    weight_tons = models.PositiveSmallIntegerField(default=24)

    class Meta:
        ordering = ["callsign"]

    def __str__(self):
        return f"{self.callsign} ({self.status})"


class CameraSensor(models.Model):
    """CCTV edge camera node monitored by ML-Core."""

    STATUS_ALERT = "ALERT"
    STATUS_ONLINE = "ONLINE"
    STATUS_OFFLINE = "OFFLINE"
    STATUS_CHOICES = [
        (STATUS_ALERT, "Alert"),
        (STATUS_ONLINE, "Online"),
        (STATUS_OFFLINE, "Offline"),
    ]

    sensor_id = models.CharField(max_length=32, unique=True)
    zone_name = models.CharField(max_length=100)
    sector_grid = models.CharField(max_length=40, default="NORTH METRO · GRID A-4")
    status = models.CharField(
        max_length=16, choices=STATUS_CHOICES, default=STATUS_ONLINE
    )
    confidence_pct = models.FloatField(default=98.4)
    latency_s = models.FloatField(default=1.4)
    latitude = models.FloatField()
    longitude = models.FloatField()
    linked_incident = models.ForeignKey(
        Incident,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="sensors",
    )

    class Meta:
        ordering = ["sensor_id"]

    def __str__(self):
        return f"{self.sensor_id} — {self.zone_name}"


class DispatchEvent(models.Model):
    """Persistent SQLite audit log of operator dispatch and routing actions."""

    ACTION_DISPATCH = "DISPATCH_UNITS"
    ACTION_SEND_ROUTE = "SEND_ROUTE"
    ACTION_CHOICES = [
        (ACTION_DISPATCH, "Dispatch Units"),
        (ACTION_SEND_ROUTE, "Send Route to Trucks"),
    ]

    incident = models.ForeignKey(
        Incident, on_delete=models.CASCADE, related_name="dispatch_events"
    )
    operator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="dispatch_events",
    )
    action = models.CharField(max_length=32, choices=ACTION_CHOICES)
    trucks_count = models.PositiveSmallIntegerField(default=0)
    route_mode = models.CharField(max_length=24, blank=True)
    notes = models.CharField(max_length=240, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} · {self.incident.code}"

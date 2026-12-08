from django.core.management.base import BaseCommand

from dashboard.models import CameraSensor, FireUnit, Incident


INCIDENTS_SEED = [
    {
        "code": "INC-409",
        "location_name": "Warehouse 7B, Dock East",
        "short_location": "Warehouse 7B",
        "sector_label": "NORTH METRO · GRID A-4",
        "severity": Incident.SEVERITY_HIGH,
        "severity_label": "HIGH SEVERITY",
        "ml_confidence": 98.4,
        "triage_latency_s": 1.4,
        "camera_id": "CCTV-14",
        "trucks_needed": 3,
        "route_accessible": True,
        "lane_width_m": 4.5,
        "route_summary": "Route accessible (4.5m)",
        "latitude": 13.9438,
        "longitude": 121.1642,
        "bypass_route_name": "Direct via Harbor Blvd (Recommended)",
        "bypass_eta": "02m 50s",
        "bypass_distance_km": 1.4,
        "bypass_min_lane_m": 4.5,
        "bridge_load_limit_t": 36,
        "truck_weight_t": 24,
        "overhead_clearance_m": 5.5,
        "hydrant_info": "Hydrant #08 within 20m",
        "direct_route_eta": "02m 50s",
        "direct_route_distance_km": 1.4,
        "direct_route_blocker": "Clear industrial corridor — no obstruction",
        "bypass_polyline_json": [
            [13.9375, 121.1585],
            [13.9401, 121.1604],
            [13.9422, 121.1628],
            [13.9438, 121.1642],
        ],
        "direct_polyline_json": [
            [13.9375, 121.1585],
            [13.9408, 121.1614],
            [13.9438, 121.1642],
        ],
        "turn_steps_json": [
            {
                "icon": "straight",
                "instruction": "Depart Station 04 onto Harbor Blvd",
                "detail": "0.6 km · 4-lane industrial arterial",
            },
            {
                "icon": "right",
                "instruction": "Turn right into Dock East Access",
                "detail": "0.5 km · 4.5m clear freight lane",
            },
            {
                "icon": "stage",
                "instruction": "Stage at Warehouse 7B Bay 3",
                "detail": "0.3 km · Hydrant #08 ready",
            },
        ],
    },
    {
        "code": "INC-411",
        "location_name": "Pine Ridge Alley",
        "short_location": "Pine Ridge",
        "sector_label": "NORTH METRO · GRID A-4",
        "severity": Incident.SEVERITY_CRITICAL,
        "severity_label": "CRITICAL",
        "ml_confidence": 99.1,
        "triage_latency_s": 1.3,
        "camera_id": "CCTV-09",
        "trucks_needed": 2,
        "route_accessible": False,
        "lane_width_m": 2.4,
        "route_summary": "Blocked (2.4m narrow)",
        "latitude": 13.9476,
        "longitude": 121.1686,
        "bypass_route_name": "Bypass via Oakwood Ave (Recommended)",
        "bypass_eta": "03m 20s",
        "bypass_distance_km": 1.8,
        "bypass_min_lane_m": 4.8,
        "bridge_load_limit_t": 32,
        "truck_weight_t": 24,
        "overhead_clearance_m": 5.2,
        "hydrant_info": "Hydrant #19 within 35m",
        "direct_route_eta": "02m 15s (BLOCKED)",
        "direct_route_distance_km": 1.2,
        "direct_route_blocker": "2.4m narrow alley (Req 3.5m) — impassable for 24t pumper",
        "bypass_polyline_json": [
            [13.9375, 121.1585],
            [13.9416, 121.1588],
            [13.9462, 121.1602],
            [13.9484, 121.1648],
            [13.9476, 121.1686],
        ],
        "direct_polyline_json": [
            [13.9375, 121.1585],
            [13.9424, 121.1636],
            [13.9452, 121.1665],
            [13.9476, 121.1686],
        ],
        "turn_steps_json": [
            {
                "icon": "straight",
                "instruction": "Head north on Harbor Blvd",
                "detail": "0.4 km · 4-lane arterial",
            },
            {
                "icon": "right",
                "instruction": "Turn right onto Oakwood Ave",
                "detail": "1.1 km · Bypasses narrow alley",
            },
            {
                "icon": "stage",
                "instruction": "Stage at Pine Ridge East",
                "detail": "0.3 km · Hydrant #19 ready",
            },
        ],
    },
    {
        "code": "INC-412",
        "location_name": "Harbor Pier 4",
        "short_location": "Harbor Pier 4",
        "sector_label": "NORTH METRO · GRID B-2",
        "severity": Incident.SEVERITY_MODERATE,
        "severity_label": "MODERATE",
        "ml_confidence": 86.1,
        "triage_latency_s": 1.5,
        "camera_id": "CCTV-22",
        "trucks_needed": 1,
        "route_accessible": True,
        "lane_width_m": 6.0,
        "route_summary": "Route accessible (6.0m)",
        "latitude": 13.9352,
        "longitude": 121.1674,
        "bypass_route_name": "Harbor Causeway South (Recommended)",
        "bypass_eta": "02m 10s",
        "bypass_distance_km": 1.1,
        "bypass_min_lane_m": 6.0,
        "bridge_load_limit_t": 40,
        "truck_weight_t": 24,
        "overhead_clearance_m": 6.0,
        "hydrant_info": "Pier Standpipe #04 within 15m",
        "direct_route_eta": "02m 10s",
        "direct_route_distance_km": 1.1,
        "direct_route_blocker": "Open 6.0m pier apron — clear access",
        "bypass_polyline_json": [
            [13.9375, 121.1585],
            [13.9364, 121.1622],
            [13.9355, 121.1651],
            [13.9352, 121.1674],
        ],
        "direct_polyline_json": [
            [13.9375, 121.1585],
            [13.9352, 121.1674],
        ],
        "turn_steps_json": [
            {
                "icon": "straight",
                "instruction": "Head east on Waterfront Dr",
                "detail": "0.5 km · 6.0m wide dock approach",
            },
            {
                "icon": "right",
                "instruction": "Enter Gate 4 Commercial Apron",
                "detail": "0.4 km · Unrestricted clearance",
            },
            {
                "icon": "stage",
                "instruction": "Stage at Harbor Pier 4 Berth B",
                "detail": "0.2 km · Pier Standpipe #04 ready",
            },
        ],
    },
]

FLEET_SEED = [
    ("ENGINE-01", "Pumper", 4000, 24),
    ("ENGINE-02", "Pumper", 4000, 24),
    ("ENGINE-03", "Pumper", 4000, 24),
    ("ENGINE-04", "Pumper", 4500, 24),
    ("TANKER-01", "Water Tanker", 10000, 28),
    ("TANKER-02", "Water Tanker", 10000, 28),
    ("TANKER-03", "Water Tanker", 8000, 26),
    ("LADDER-01", "Aerial Ladder", 2500, 28),
    ("LADDER-02", "Aerial Ladder", 2500, 28),
    ("RESCUE-01", "Heavy Rescue", 1500, 18),
    ("RESCUE-02", "Rapid Intervention", 1200, 14),
    ("COMMAND-04", "Mobile Command", 0, 10),
]

SENSORS_SEED = [
    ("CCTV-14", "Warehouse 7B, Dock East", "NORTH METRO · GRID A-4", CameraSensor.STATUS_ALERT, 98.4, 1.4, 13.9438, 121.1642, "INC-409"),
    ("CCTV-09", "Pine Ridge Alley Junction", "NORTH METRO · GRID A-4", CameraSensor.STATUS_ALERT, 99.1, 1.3, 13.9476, 121.1686, "INC-411"),
    ("CCTV-22", "Harbor Pier 4 Cargo Berth", "NORTH METRO · GRID B-2", CameraSensor.STATUS_ALERT, 86.1, 1.5, 13.9352, 121.1674, "INC-412"),
    ("CCTV-01", "Harbor Blvd Arterial North", "NORTH METRO · GRID A-2", CameraSensor.STATUS_ONLINE, 99.0, 1.1, 13.9412, 121.1591, None),
    ("CCTV-07", "Oakwood Ave Bypass Corridor", "NORTH METRO · GRID A-3", CameraSensor.STATUS_ONLINE, 98.7, 1.2, 13.9465, 121.1620, None),
    ("CCTV-18", "Station 04 Perimeter Gate", "NORTH METRO · GRID A-1", CameraSensor.STATUS_ONLINE, 99.4, 1.0, 13.9375, 121.1585, None),
]


class Command(BaseCommand):
    help = "Seed SQLite with the Figma dispatch incidents, 12 fleet units, and CCTV sensors."

    def handle(self, *args, **options):
        incidents_by_code = {}
        inc_created = 0
        for item in INCIDENTS_SEED:
            obj, created = Incident.objects.update_or_create(
                code=item["code"], defaults=item
            )
            incidents_by_code[obj.code] = obj
            if created:
                inc_created += 1

        unit_created = 0
        for callsign, unit_type, capacity, weight in FLEET_SEED:
            _, created = FireUnit.objects.get_or_create(
                callsign=callsign,
                defaults={
                    "unit_type": unit_type,
                    "station_name": "Station 04",
                    "status": FireUnit.STATUS_AVAILABLE,
                    "water_capacity_l": capacity,
                    "weight_tons": weight,
                },
            )
            if created:
                unit_created += 1

        sensor_created = 0
        for (
            sensor_id,
            zone_name,
            grid,
            status,
            conf,
            latency,
            lat,
            lng,
            inc_code,
        ) in SENSORS_SEED:
            _, created = CameraSensor.objects.update_or_create(
                sensor_id=sensor_id,
                defaults={
                    "zone_name": zone_name,
                    "sector_grid": grid,
                    "status": status,
                    "confidence_pct": conf,
                    "latency_s": latency,
                    "latitude": lat,
                    "longitude": lng,
                    "linked_incident": incidents_by_code.get(inc_code),
                },
            )
            if created:
                sensor_created += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded dashboard SQLite data: {len(INCIDENTS_SEED)} incidents ({inc_created} new), "
                f"{len(FLEET_SEED)} fleet units ({unit_created} new), "
                f"{len(SENSORS_SEED)} CCTV sensors ({sensor_created} new)."
            )
        )

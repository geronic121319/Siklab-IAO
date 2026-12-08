from django.core.management.base import BaseCommand

from dashboard.models import CameraSensor, FireUnit, Incident


INCIDENTS_SEED = [
    {
        "code": "INC-409",
        "location_name": "Ayala Hwy, Brgy. Marawoy (Near SM City Lipa)",
        "short_location": "Ayala Hwy · Marawoy",
        "sector_label": "LIPA CITY · BATANGAS",
        "severity": Incident.SEVERITY_HIGH,
        "severity_label": "HIGH SEVERITY",
        "ml_confidence": 98.4,
        "triage_latency_s": 1.4,
        "camera_id": "CCTV-14",
        "trucks_needed": 3,
        "route_accessible": True,
        "lane_width_m": 6.5,
        "route_summary": "Route accessible (6.5m highway)",
        "latitude": 13.9565,
        "longitude": 121.1640,
        "bypass_route_name": "Via Pres. J.P. Laurel Hwy → Ayala Hwy",
        "bypass_eta": "04m 10s",
        "bypass_distance_km": 2.1,
        "bypass_min_lane_m": 6.5,
        "bridge_load_limit_t": 36,
        "truck_weight_t": 24,
        "overhead_clearance_m": 5.5,
        "hydrant_info": "Lipa Hydrant #08 within 25m",
        "direct_route_eta": "04m 10s",
        "direct_route_distance_km": 2.1,
        "direct_route_blocker": "Wide 4-lane highway — clear apparatus access",
        "bypass_polyline_json": [
            [13.9412, 121.1632],
            [13.9465, 121.1626],
            [13.9518, 121.1631],
            [13.9565, 121.1640],
        ],
        "direct_polyline_json": [
            [13.9412, 121.1632],
            [13.9488, 121.1636],
            [13.9565, 121.1640],
        ],
        "turn_steps_json": [
            {
                "icon": "straight",
                "instruction": "Depart BFP Lipa Central toward CM Recto Ave",
                "detail": "0.4 km · Poblacion arterial",
            },
            {
                "icon": "right",
                "instruction": "Continue north onto Ayala Hwy",
                "detail": "1.4 km · 6.5m wide commercial corridor",
            },
            {
                "icon": "stage",
                "instruction": "Stage at Brgy. Marawoy (SM City Lipa East)",
                "detail": "0.3 km · Lipa Hydrant #08 ready",
            },
        ],
    },
    {
        "code": "INC-411",
        "location_name": "Morada St. Alley, Brgy. 7 Poblacion, Lipa",
        "short_location": "Poblacion · Brgy. 7",
        "sector_label": "LIPA CITY · POBLACION",
        "severity": Incident.SEVERITY_CRITICAL,
        "severity_label": "CRITICAL",
        "ml_confidence": 99.1,
        "triage_latency_s": 1.3,
        "camera_id": "CCTV-09",
        "trucks_needed": 2,
        "route_accessible": False,
        "lane_width_m": 2.4,
        "route_summary": "Blocked (2.4m narrow alley)",
        "latitude": 13.9408,
        "longitude": 121.1586,
        "bypass_route_name": "Bypass via CM Recto Ave & Gen. Luna St.",
        "bypass_eta": "03m 20s",
        "bypass_distance_km": 1.5,
        "bypass_min_lane_m": 4.8,
        "bridge_load_limit_t": 32,
        "truck_weight_t": 24,
        "overhead_clearance_m": 5.2,
        "hydrant_info": "Lipa Hydrant #19 within 35m",
        "direct_route_eta": "02m 15s (BLOCKED)",
        "direct_route_distance_km": 0.8,
        "direct_route_blocker": "2.4m narrow Poblacion alley (Req 3.5m) — impassable for 24t pumper",
        "bypass_polyline_json": [
            [13.9412, 121.1632],
            [13.9432, 121.1618],
            [13.9430, 121.1588],
            [13.9408, 121.1586],
        ],
        "direct_polyline_json": [
            [13.9412, 121.1632],
            [13.9410, 121.1609],
            [13.9408, 121.1586],
        ],
        "turn_steps_json": [
            {
                "icon": "straight",
                "instruction": "Head west on CM Recto Ave",
                "detail": "0.5 km · Lipa Poblacion main road",
            },
            {
                "icon": "right",
                "instruction": "Turn onto Gen. Luna St. bypass",
                "detail": "0.7 km · Bypasses narrow inner alley",
            },
            {
                "icon": "stage",
                "instruction": "Stage at Brgy. 7 Poblacion Perimeter",
                "detail": "0.3 km · Lipa Hydrant #19 ready",
            },
        ],
    },
    {
        "code": "INC-412",
        "location_name": "J.P. Laurel Hwy, Mataas na Lupa (Near NU Lipa)",
        "short_location": "J.P. Laurel · Mataas na Lupa",
        "sector_label": "LIPA CITY · WEST CORRIDOR",
        "severity": Incident.SEVERITY_MODERATE,
        "severity_label": "MODERATE",
        "ml_confidence": 86.1,
        "triage_latency_s": 1.5,
        "camera_id": "CCTV-22",
        "trucks_needed": 1,
        "route_accessible": True,
        "lane_width_m": 6.0,
        "route_summary": "Route accessible (6.0m highway)",
        "latitude": 13.9488,
        "longitude": 121.1558,
        "bypass_route_name": "Via Pres. J.P. Laurel Hwy Westbound",
        "bypass_eta": "03m 45s",
        "bypass_distance_km": 1.9,
        "bypass_min_lane_m": 6.0,
        "bridge_load_limit_t": 40,
        "truck_weight_t": 24,
        "overhead_clearance_m": 6.0,
        "hydrant_info": "Mataas na Lupa Standpipe #04 within 20m",
        "direct_route_eta": "03m 45s",
        "direct_route_distance_km": 1.9,
        "direct_route_blocker": "Open 6.0m national highway — clear access",
        "bypass_polyline_json": [
            [13.9412, 121.1632],
            [13.9442, 121.1601],
            [13.9469, 121.1574],
            [13.9488, 121.1558],
        ],
        "direct_polyline_json": [
            [13.9412, 121.1632],
            [13.9488, 121.1558],
        ],
        "turn_steps_json": [
            {
                "icon": "straight",
                "instruction": "Head northwest on Pres. J.P. Laurel Hwy",
                "detail": "1.2 km · 6.0m wide national highway",
            },
            {
                "icon": "right",
                "instruction": "Approach Mataas na Lupa Commercial Strip",
                "detail": "0.5 km · Unrestricted clearance",
            },
            {
                "icon": "stage",
                "instruction": "Stage near Robinsons / NU Lipa Frontage",
                "detail": "0.2 km · Standpipe #04 ready",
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
    ("CCTV-14", "Ayala Hwy · Brgy. Marawoy (SM Lipa)", "LIPA CITY · BATANGAS", CameraSensor.STATUS_ALERT, 98.4, 1.4, 13.9565, 121.1640, "INC-409"),
    ("CCTV-09", "Morada St. · Brgy. 7 Poblacion, Lipa", "LIPA CITY · POBLACION", CameraSensor.STATUS_ALERT, 99.1, 1.3, 13.9408, 121.1586, "INC-411"),
    ("CCTV-22", "J.P. Laurel Hwy · Mataas na Lupa", "LIPA CITY · WEST CORRIDOR", CameraSensor.STATUS_ALERT, 86.1, 1.5, 13.9488, 121.1558, "INC-412"),
    ("CCTV-01", "CM Recto Ave · Lipa City Plaza", "LIPA CITY · POBLACION", CameraSensor.STATUS_ONLINE, 99.0, 1.1, 13.9412, 121.1632, None),
    ("CCTV-07", "Big Ben · Ayala Hwy Junction", "LIPA CITY · BATANGAS", CameraSensor.STATUS_ONLINE, 98.7, 1.2, 13.9492, 121.1618, None),
    ("CCTV-18", "BFP Lipa Central Station Gate", "LIPA CITY · POBLACION", CameraSensor.STATUS_ONLINE, 99.4, 1.0, 13.9412, 121.1632, None),
]


class Command(BaseCommand):
    help = "Seed SQLite with Lipa City, Batangas dispatch incidents, 12 fleet units, and CCTV sensors."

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
                    "station_name": "BFP Lipa Central (Station 04)",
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
                f"Seeded Lipa City dashboard SQLite data: {len(INCIDENTS_SEED)} incidents ({inc_created} new), "
                f"{len(FLEET_SEED)} fleet units ({unit_created} new), "
                f"{len(SENSORS_SEED)} CCTV sensors ({sensor_created} new)."
            )
        )

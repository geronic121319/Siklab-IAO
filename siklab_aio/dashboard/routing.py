import json
import math
import time
from urllib.error import URLError
from urllib.request import Request, urlopen


OSRM_BASE_URL = "https://router.project-osrm.org"
OSRM_CACHE_TTL_SECONDS = 300
_ROUTE_CACHE = {}


def clear_route_cache():
    """Clear the in-memory OSRM response cache (useful in tests and forced refreshes)."""
    _ROUTE_CACHE.clear()


def haversine_km(lat1, lng1, lat2, lng2):
    """Return great-circle distance in kilometers between two WGS84 points."""
    radius_km = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lng = math.radians(lng2 - lng1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(d_lng / 2) ** 2
    )
    return round(radius_km * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


def format_eta(seconds):
    """Format duration in seconds into dispatch-style 'MMm SSs'."""
    total_seconds = max(int(round(seconds)), 1)
    minutes, secs = divmod(total_seconds, 60)
    if minutes >= 60:
        hours, minutes = divmod(minutes, 60)
        return f"{hours}h {minutes:02d}m"
    return f"{minutes:02d}m {secs:02d}s"


def _step_icon_from_maneuver(maneuver):
    m_type = (maneuver or {}).get("type", "")
    modifier = (maneuver or {}).get("modifier", "")
    if m_type == "arrive":
        return "stage"
    if "right" in modifier or "left" in modifier or m_type in {"turn", "roundabout", "fork"}:
        return "right"
    return "straight"


def _format_step_instruction(step):
    maneuver = step.get("maneuver") or {}
    m_type = maneuver.get("type", "continue")
    modifier = maneuver.get("modifier", "")
    road = (step.get("name") or "").strip()

    if m_type == "depart":
        return f"Depart onto {road}" if road else "Depart Station 04"
    if m_type == "arrive":
        return f"Arrive at {road}" if road else "Stage at incident perimeter"
    if m_type == "roundabout":
        return f"Exit roundabout onto {road}" if road else "Proceed through roundabout"
    if modifier:
        action = f"Turn {modifier}" if m_type == "turn" else f"Continue {modifier}"
        return f"{action} onto {road}" if road else action
    return f"Continue on {road}" if road else "Continue straight"


def _parse_osrm_route(route, hydrant_info="", max_steps=6):
    geometry = (route.get("geometry") or {}).get("coordinates") or []
    # OSRM GeoJSON uses [lng, lat]; Leaflet expects [lat, lng]
    polyline = [[coord[1], coord[0]] for coord in geometry if len(coord) >= 2]
    distance_km = round(float(route.get("distance", 0.0)) / 1000.0, 2)
    duration_s = float(route.get("duration", 0.0))

    raw_steps = []
    legs = route.get("legs") or []
    if legs:
        raw_steps = legs[0].get("steps") or []

    parsed_steps = []
    for idx, step in enumerate(raw_steps):
        maneuver = step.get("maneuver") or {}
        m_type = maneuver.get("type", "")
        step_dist_m = float(step.get("distance", 0.0))
        if step_dist_m < 15 and m_type not in {"depart", "arrive"}:
            continue

        dist_label = (
            f"{round(step_dist_m / 1000.0, 2)} km"
            if step_dist_m >= 1000
            else f"{int(round(step_dist_m))} m"
        )
        road_ref = (step.get("ref") or "").strip()
        if m_type == "arrive" and hydrant_info:
            detail = f"{dist_label} · {hydrant_info}"
        elif road_ref:
            detail = f"{dist_label} · {road_ref}"
        else:
            detail = f"{dist_label} · Live OSRM road segment"

        parsed_steps.append(
            {
                "icon": _step_icon_from_maneuver(maneuver),
                "instruction": _format_step_instruction(step),
                "detail": detail,
            }
        )

    if len(parsed_steps) > max_steps:
        parsed_steps = parsed_steps[: max_steps - 1] + [parsed_steps[-1]]

    return {
        "polyline": polyline,
        "distance_km": distance_km,
        "duration_s": round(duration_s, 1),
        "eta": format_eta(duration_s),
        "steps": parsed_steps,
    }


def _fallback_payload(origin_lat, origin_lng, incident):
    direct_dist = incident.direct_route_distance_km or haversine_km(
        origin_lat, origin_lng, incident.latitude, incident.longitude
    )
    bypass_dist = incident.bypass_distance_km or round(direct_dist * 1.25, 2)
    return {
        "source": "OFFLINE_FALLBACK",
        "bypass": {
            "polyline": incident.bypass_polyline_json,
            "distance_km": bypass_dist,
            "eta": incident.bypass_eta,
            "steps": incident.turn_steps_json,
        },
        "direct": {
            "polyline": incident.direct_polyline_json,
            "distance_km": direct_dist,
            "eta": incident.direct_route_eta,
            "steps": incident.turn_steps_json,
        },
    }


def fetch_live_osrm_routes(
    origin_lat,
    origin_lng,
    incident,
    timeout=3.5,
    force_refresh=False,
):
    """
    Fetch real driving polylines, ETAs, and turn-by-turn steps from public OSRM.
    Falls back cleanly to the seeded SQLite/Haversine route on timeout or network error.
    """
    cache_key = (
        round(origin_lat, 5),
        round(origin_lng, 5),
        incident.code,
        round(incident.latitude, 5),
        round(incident.longitude, 5),
    )
    now = time.monotonic()
    if not force_refresh and cache_key in _ROUTE_CACHE:
        cached_at, cached_data = _ROUTE_CACHE[cache_key]
        if now - cached_at < OSRM_CACHE_TTL_SECONDS:
            return cached_data

    url = (
        f"{OSRM_BASE_URL}/route/v1/driving/"
        f"{origin_lng},{origin_lat};{incident.longitude},{incident.latitude}"
        "?overview=full&geometries=geojson&steps=true&alternatives=true"
    )
    req = Request(
        url,
        headers={
            "User-Agent": "SIKLAB.AIO/1.0 (thesis-dispatch-routing)",
            "Accept": "application/json",
        },
    )

    try:
        with urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except (URLError, TimeoutError, ValueError, OSError):
        return _fallback_payload(origin_lat, origin_lng, incident)

    routes = body.get("routes") or []
    if body.get("code") != "Ok" or not routes:
        return _fallback_payload(origin_lat, origin_lng, incident)

    primary = _parse_osrm_route(routes[0], hydrant_info=incident.hydrant_info)
    if len(routes) > 1:
        alternative = _parse_osrm_route(routes[1], hydrant_info=incident.hydrant_info)
    else:
        alternative = primary

    # If the direct alley is blocked, present the alternative road route as bypass (when available)
    if not incident.route_accessible and len(routes) > 1:
        bypass_route = alternative
        direct_route = primary
    else:
        bypass_route = primary
        direct_route = alternative if len(routes) > 1 else primary

    # Keep seeded steps if OSRM returns empty steps
    if not bypass_route["steps"]:
        bypass_route["steps"] = incident.turn_steps_json
    if not direct_route["steps"]:
        direct_route["steps"] = incident.turn_steps_json

    result = {
        "source": "OSRM_LIVE",
        "bypass": bypass_route,
        "direct": direct_route,
    }
    _ROUTE_CACHE[cache_key] = (now, result)
    return result

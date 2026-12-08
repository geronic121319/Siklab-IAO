from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_POST

from .models import CameraSensor, DispatchEvent, FireUnit, Incident
from .routing import fetch_live_osrm_routes


STATION_04_COORDS = [13.9412, 121.1632]


def _authenticate_operator(request, identifier, password):
    """Authenticate by username first, then fall back to case-insensitive email lookup."""
    user = authenticate(request, username=identifier, password=password)
    if user is not None:
        return user

    if "@" in identifier:
        User = get_user_model()
        for candidate in User.objects.filter(email__iexact=identifier, is_active=True):
            user = authenticate(
                request,
                username=candidate.get_username(),
                password=password,
            )
            if user is not None:
                return user

    return None


def _serialize_incident_for_map(incident):
    return {
        "code": incident.code,
        "location_name": incident.location_name,
        "short_location": incident.short_location,
        "sector_label": incident.sector_label,
        "severity": incident.severity,
        "severity_label": incident.severity_label,
        "ml_confidence": incident.ml_confidence,
        "camera_id": incident.camera_id,
        "trucks_needed": incident.trucks_needed,
        "trucks_dispatched": incident.trucks_dispatched,
        "truck_word": incident.truck_word,
        "route_accessible": incident.route_accessible,
        "lane_width_m": incident.lane_width_m,
        "route_summary": incident.route_summary,
        "status": incident.status,
        "lat": incident.latitude,
        "lng": incident.longitude,
        "bypass_route_name": incident.bypass_route_name,
        "bypass_eta": incident.bypass_eta,
        "bypass_distance_km": incident.bypass_distance_km,
        "bypass_min_lane_m": incident.bypass_min_lane_m,
        "bridge_load_limit_t": incident.bridge_load_limit_t,
        "truck_weight_t": incident.truck_weight_t,
        "overhead_clearance_m": incident.overhead_clearance_m,
        "hydrant_info": incident.hydrant_info,
        "direct_route_eta": incident.direct_route_eta,
        "direct_route_distance_km": incident.direct_route_distance_km,
        "direct_route_blocker": incident.direct_route_blocker,
        "route_sent_to_trucks": incident.route_sent_to_trucks,
        "bypass_polyline": incident.bypass_polyline_json,
        "direct_polyline": incident.direct_polyline_json,
        "turn_steps": incident.turn_steps_json,
    }


def index(request):
    """Render the SIKLAB.AIO landing page."""
    return render(request, "dashboard/index.html")


def login_view(request):
    """Authenticate an operator against SQLite or render the login page."""
    if request.user.is_authenticated:
        return redirect("dashboard:home")

    next_url = request.POST.get("next") or request.GET.get("next", "")
    context = {
        "next": next_url,
        "operator_id": "",
        "remember": False,
        "error_message": "",
    }

    if request.method == "POST":
        operator_id = request.POST.get("operator_id", "").strip()
        passcode = request.POST.get("passcode", "")
        remember = bool(request.POST.get("remember"))

        context["operator_id"] = operator_id
        context["remember"] = remember

        if not operator_id or not passcode:
            context["error_message"] = (
                "Please enter both your Operator ID/Email and Passcode."
            )
            return render(request, "dashboard/login.html", context)

        user = _authenticate_operator(request, operator_id, passcode)
        if user is None:
            context["error_message"] = "Invalid Operator ID/Email or passcode."
            return render(request, "dashboard/login.html", context)

        login(request, user)
        if remember:
            request.session.set_expiry(None)
        else:
            request.session.set_expiry(0)

        if next_url and url_has_allowed_host_and_scheme(
            url=next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            return redirect(next_url)

        return redirect("dashboard:home")

    return render(request, "dashboard/login.html", context)


@require_POST
def logout_view(request):
    """Sign out the current user and return to the login page."""
    logout(request)
    return redirect("dashboard:login")


@login_required
def dashboard_home(request):
    """Render the protected SIKLAB.AIO Dispatch Dashboard (Figma #17:988)."""
    incidents = list(Incident.objects.prefetch_related("assigned_units").all())
    fleet_units = list(FireUnit.objects.all())

    active_count = len(incidents)
    high_sev_count = sum(1 for i in incidents if i.is_high_severity)
    trucks_needed_total = sum(i.trucks_needed for i in incidents)
    fleet_total = len(fleet_units)
    available_fleet_count = sum(
        1 for u in fleet_units if u.status == FireUnit.STATUS_AVAILABLE
    )
    accessible_count = sum(1 for i in incidents if i.route_accessible)
    blocked_count = active_count - accessible_count

    if incidents:
        avg_triage_s = round(
            sum(i.triage_latency_s for i in incidents) / len(incidents), 1
        )
    else:
        avg_triage_s = 1.4

    selected_code = request.GET.get("selected", "")
    selected_incident = next(
        (i for i in incidents if i.code == selected_code),
        incidents[0] if incidents else None,
    )

    recent_events = DispatchEvent.objects.select_related("incident", "operator")[:6]

    context = {
        "active_nav": "overview",
        "incidents": incidents,
        "selected_incident": selected_incident,
        "active_count": active_count,
        "high_sev_count": high_sev_count,
        "trucks_needed_total": trucks_needed_total,
        "fleet_total": fleet_total,
        "available_fleet_count": available_fleet_count,
        "accessible_count": accessible_count,
        "blocked_count": blocked_count,
        "avg_triage_s": avg_triage_s,
        "triage_accuracy_pct": 98.4,
        "recent_events": recent_events,
        "map_payload": {
            "station": {
                "name": "BFP Lipa Central (Station 04)",
                "lat": STATION_04_COORDS[0],
                "lng": STATION_04_COORDS[1],
            },
            "selected_code": selected_incident.code if selected_incident else "",
            "incidents": [_serialize_incident_for_map(i) for i in incidents],
        },
    }
    return render(request, "dashboard/dashboard.html", context)


@login_required
def route_access_map(request, code=None):
    """Render the protected Route & Access Map screen (Figma #17:1275)."""
    incidents = list(Incident.objects.prefetch_related("assigned_units").all())
    if code:
        incident = get_object_or_404(Incident, code=code)
    else:
        incident = (
            Incident.objects.filter(code="INC-411").first()
            or Incident.objects.filter(route_accessible=False).first()
            or Incident.objects.first()
        )

    recent_events = (
        incident.dispatch_events.select_related("operator")[:5] if incident else []
    )
    assigned_units = list(incident.assigned_units.all()) if incident else []

    context = {
        "active_nav": "incidents",
        "incident": incident,
        "incidents": incidents,
        "assigned_units": assigned_units,
        "recent_events": recent_events,
        "route_map_payload": {
            "station": {
                "name": "BFP Lipa Central (Station 04)",
                "lat": STATION_04_COORDS[0],
                "lng": STATION_04_COORDS[1],
            },
            "incident": _serialize_incident_for_map(incident) if incident else None,
        },
    }
    return render(request, "dashboard/route_map.html", context)


@login_required
@require_POST
def dispatch_incident(request, code):
    """Assign available Station 04 units to an incident and persist to SQLite."""
    incident = get_object_or_404(Incident, code=code)
    already_assigned = incident.assigned_units.count()
    remaining_needed = max(incident.trucks_needed - already_assigned, 0)

    newly_assigned = []
    if remaining_needed > 0:
        available_units = list(
            FireUnit.objects.filter(status=FireUnit.STATUS_AVAILABLE)[:remaining_needed]
        )
        for unit in available_units:
            unit.status = FireUnit.STATUS_DISPATCHED
            unit.assigned_incident = incident
            unit.save(update_fields=["status", "assigned_incident"])
            newly_assigned.append(unit.callsign)

    total_assigned = incident.assigned_units.count()
    incident.trucks_dispatched = total_assigned
    incident.status = Incident.STATUS_DISPATCHED
    incident.save(update_fields=["trucks_dispatched", "status", "updated_at"])

    if newly_assigned:
        note = f"Dispatched {', '.join(newly_assigned)} to {incident.location_name}."
    else:
        note = f"Confirmed dispatch of {total_assigned} unit(s) for {incident.location_name}."

    DispatchEvent.objects.create(
        incident=incident,
        operator=request.user,
        action=DispatchEvent.ACTION_DISPATCH,
        trucks_count=total_assigned,
        route_mode="bypass" if not incident.route_accessible else "direct",
        notes=note,
    )
    messages.success(request, f"{incident.code}: {note}")

    next_url = request.POST.get("next", "")
    if next_url and url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(next_url)

    return redirect("dashboard:home")


@login_required
@require_POST
def send_route_to_trucks(request, code):
    """Transmit the selected AI bypass or direct route to apparatus and persist in SQLite."""
    incident = get_object_or_404(Incident, code=code)
    route_mode = request.POST.get("route_mode", "bypass")
    if route_mode not in {"bypass", "direct"}:
        route_mode = "bypass"

    # Auto-assign required units if none are assigned yet
    if incident.assigned_units.count() == 0:
        available_units = list(
            FireUnit.objects.filter(status=FireUnit.STATUS_AVAILABLE)[
                : incident.trucks_needed
            ]
        )
        for unit in available_units:
            unit.status = FireUnit.STATUS_EN_ROUTE
            unit.assigned_incident = incident
            unit.save(update_fields=["status", "assigned_incident"])
    else:
        incident.assigned_units.update(status=FireUnit.STATUS_EN_ROUTE)

    total_assigned = incident.assigned_units.count()
    incident.trucks_dispatched = total_assigned
    incident.route_sent_to_trucks = True
    incident.route_sent_at = timezone.now()
    incident.status = (
        Incident.STATUS_REROUTED
        if route_mode == "bypass" and not incident.route_accessible
        else Incident.STATUS_DISPATCHED
    )
    incident.save(
        update_fields=[
            "trucks_dispatched",
            "route_sent_to_trucks",
            "route_sent_at",
            "status",
            "updated_at",
        ]
    )

    route_label = (
        incident.bypass_route_name
        if route_mode == "bypass"
        else f"Direct route to {incident.location_name}"
    )
    note = f"Sent '{route_label}' to {total_assigned} truck(s)."
    DispatchEvent.objects.create(
        incident=incident,
        operator=request.user,
        action=DispatchEvent.ACTION_SEND_ROUTE,
        trucks_count=total_assigned,
        route_mode=route_mode,
        notes=note,
    )
    messages.success(request, f"{incident.code}: {note}")
    return redirect("dashboard:route_detail", code=incident.code)


@login_required
def sensors_view(request):
    """Render the protected CCTV Sensors monitor tab."""
    sensors = list(CameraSensor.objects.select_related("linked_incident").all())
    alert_count = sum(1 for s in sensors if s.status == CameraSensor.STATUS_ALERT)
    online_count = sum(1 for s in sensors if s.status != CameraSensor.STATUS_OFFLINE)
    context = {
        "active_nav": "sensors",
        "sensors": sensors,
        "alert_count": alert_count,
        "online_count": online_count,
        "total_count": len(sensors),
    }
    return render(request, "dashboard/sensors.html", context)


@login_required
def units_view(request):
    """Render the protected Fire Units & Fleet status tab."""
    units = list(FireUnit.objects.select_related("assigned_incident").all())
    available_count = sum(1 for u in units if u.status == FireUnit.STATUS_AVAILABLE)
    deployed_count = sum(
        1
        for u in units
        if u.status in {FireUnit.STATUS_DISPATCHED, FireUnit.STATUS_EN_ROUTE}
    )
    context = {
        "active_nav": "units",
        "units": units,
        "total_count": len(units),
        "available_count": available_count,
        "deployed_count": deployed_count,
    }
    return render(request, "dashboard/units.html", context)


@login_required
@require_POST
def release_unit(request, unit_id):
    """Return a dispatched unit to AVAILABLE status in SQLite."""
    unit = get_object_or_404(FireUnit, pk=unit_id)
    prev_incident = unit.assigned_incident
    unit.status = FireUnit.STATUS_AVAILABLE
    unit.assigned_incident = None
    unit.save(update_fields=["status", "assigned_incident"])

    if prev_incident is not None:
        remaining = prev_incident.assigned_units.count()
        prev_incident.trucks_dispatched = remaining
        if remaining == 0:
            prev_incident.status = Incident.STATUS_ACTIVE
            prev_incident.route_sent_to_trucks = False
        prev_incident.save(
            update_fields=[
                "trucks_dispatched",
                "status",
                "route_sent_to_trucks",
                "updated_at",
            ]
        )

    messages.success(request, f"{unit.callsign} returned to Station 04 (AVAILABLE).")
    return redirect("dashboard:units")


@login_required
@require_GET
def live_route_api(request, code):
    """Return live OSRM road polylines, ETAs, and turn-by-turn steps (with offline fallback)."""
    incident = get_object_or_404(Incident, code=code)
    force_refresh = request.GET.get("refresh") in {"1", "true", "yes"}
    route_data = fetch_live_osrm_routes(
        STATION_04_COORDS[0],
        STATION_04_COORDS[1],
        incident,
        force_refresh=force_refresh,
    )
    return JsonResponse(
        {
            "code": incident.code,
            "location_name": incident.location_name,
            "route_accessible": incident.route_accessible,
            **route_data,
        }
    )

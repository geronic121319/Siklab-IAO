# 02 — Dispatch Dashboard & Route Access Map (Figma Wireframe + SQLite Persistence)

**Date:** December 9, 2026  
**Figma Source:** `siklab.AIO` — **Dispatch Dashboard** (`#17:988`) & **Route & Access Map** (`#17:1275`)  
**Scope:** Full implementation of both operator screens plus working `Sensors` and `Units` navigation views, backed by SQLite models, interactive dark Leaflet maps with offline SVG fallbacks, and persistent dispatch/routing actions.

---

## 1. Progress Summary & Context

With SQLite login and protected `/dashboard/` routing complete in [01-sqlite-authentication.md](01-sqlite-authentication.md), the next milestone was replacing the `/dashboard/` placeholder with the real operator console designed in Figma—specifically the **Dispatch Dashboard** (`#17:988`) and **Route & Access Map** (`#17:1275`) screens—while persisting dispatch and routing actions in SQLite.

---

## 2. What Changed

| File / Directory | Action | Description |
| :--- | :--- | :--- |
| `siklab_aio/dashboard/static/dashboard/assets/icon-*.svg` (8 files) | Added | Exported crisp SVG icons directly from Figma (`icon-station.svg`, `icon-dispatch.svg`, `icon-map-grid.svg`, `icon-send-route.svg`, `icon-nav-map.svg`, `icon-step-straight.svg`, `icon-step-right.svg`, `icon-step-stage.svg`). |
| `siklab_aio/dashboard/models.py` | Modified | Added 4 SQLite models: `Incident`, `FireUnit`, `CameraSensor`, and `DispatchEvent`. |
| `siklab_aio/dashboard/migrations/0001_initial.py` | Added | Initial Django migration creating the 4 SQLite tables. |
| `siklab_aio/dashboard/admin.py` | Modified | Registered all 4 models in Django Admin (`/admin/`) with list filters and search fields. |
| `siklab_aio/dashboard/management/commands/seed_dashboard.py` | Added | Idempotent management command seeding the 3 Figma incidents (`INC-409`, `INC-411`, `INC-412`), 12 Station 04 fleet units, and 6 CCTV edge sensors. |
| `siklab_aio/dashboard/views.py` & `urls.py` | Modified | Added `dashboard_home` (`/dashboard/`), `route_access_map` (`/dashboard/routes/` & `/dashboard/routes/<code>/`), `dispatch_incident` (`POST`), `send_route_to_trucks` (`POST`), `sensors_view` (`/dashboard/sensors/`), `units_view` (`/dashboard/units/`), and `release_unit` (`POST`). |
| `siklab_aio/dashboard/templates/dashboard/base_app.html` | Added | Shared Figma App Shell Header (`#100E0D` bar, primary nav, `ML-CORE · 142 ONLINE` pill, `Station 04` operator chip, `Sign Out` form, and action toast banners). |
| `siklab_aio/dashboard/templates/dashboard/dashboard.html` | Modified | Full Dispatch Dashboard (`#17:988`): 4-card KPI strip, interactive dark Leaflet CCTV & Route Access Map with live sector callout, filterable Incident Queue (`All` / `Accessible` / `Blocked`), AI Dispatch & Route Plan table, and Quick Dispatch modal. |
| `siklab_aio/dashboard/templates/dashboard/route_map.html` | Added | Full Route & Access Map (`#17:1275`): Truck Navigation Map with `AI Bypass (Clear)` vs `Direct (Blocked)` toggle, route legend, active telemetry overlay, dynamic Truck Clearance card (`PASS` / `BLOCKED`), Turn-by-Turn steps, and persistent `Send Route to Trucks` button. |
| `siklab_aio/dashboard/templates/dashboard/sensors.html` & `units.html` | Added | Working `Sensors` and `Units` tabs so every top-bar navigation link is functional, including unit recall (`Recall Unit`) to reset dispatched trucks back to `AVAILABLE`. |
| `siklab_aio/dashboard/tests.py` | Modified | Expanded test suite from 13 to 19 tests covering all new SVG assets, dashboard KPIs, route map views, SQLite dispatch/reroute persistence, sensors, units, and unit recall. |

---

## 3. Why Each Change Was Necessary

1. **SQLite Operational Models (`Incident`, `FireUnit`, `CameraSensor`, `DispatchEvent`):**
   - Keeps the entire demo interactive and persistent across page reloads: clicking **Dispatch 3**, **Dispatch 1**, **Dispatch Unit**, or **Send Route to Trucks** actually allocates Station 04 apparatus, updates incident state, and writes an audit record in SQLite.
   - Pairing `seed_dashboard` with `Recall Unit` on `/dashboard/units/` lets the team repeatedly demo end-to-end dispatch flows without manually resetting the database.

2. **Interactive Dark Leaflet Map + Offline SVG Fallback:**
   - Uses Leaflet with dark CARTO tiles (`dark_all`) to match the `#100E0D` tactical aesthetic while supporting clickable markers, thermal radius rings, and live blue/crimson polylines.
   - Keeps a stylized dark tactical SVG layer directly behind the Leaflet canvas so the map panels still look crisp and legible even if presented offline or without tile access.

3. **Shared App Shell Header (`base_app.html`) & Complete Navigation:**
   - Both Figma screens specify verbatim header parity (`Overview`, `Incidents`, `Sensors`, `Units`, `ML-CORE · 142 ONLINE`, `Station 04`). Implementing `Sensors` and `Units` ensures zero broken links during live demos and thesis reviews.

---

## 4. How It Was Built

### Screen & Data Flow

```mermaid
flowchart LR
    L["/login/ (SQLite auth_user)"] -->|"Authenticated"| O["/dashboard/ (Overview — Figma #17:988)"]
    O -->|"Click Reroute / Incidents"| R["/dashboard/routes/INC-411/ (Route Map — Figma #17:1275)"]
    O -->|"POST /dashboard/incidents/<code>/dispatch/"| DB[("SQLite db.sqlite3\nIncident · FireUnit · DispatchEvent")]
    R -->|"POST /dashboard/incidents/<code>/send-route/"| DB
    O -->|"Nav: Sensors"| S["/dashboard/sensors/ (CameraSensor)"]
    O -->|"Nav: Units"| U["/dashboard/units/ (FireUnit + Recall)"]
    U -->|"POST /dashboard/units/<id>/release/"| DB
```

### Interactive Features Wired to Figma Controls
- **Queue Filter (`All` / `Accessible` / `Blocked`):** Filters the CCTV Incident Queue client-side without page reload.
- **Incident Selection:** Clicking any queue card or map marker updates the Active Sector Callout Overlay and re-centers/highlights the route polyline on the Leaflet map.
- **Route Mode Switcher (`AI Bypass (Clear)` vs `Direct (Blocked)`):** Dynamically updates polyline emphasis on the map, the bottom Route Telemetry Overlay, the Truck Clearance badge (`PASS` vs `BLOCKED`), and the hidden `route_mode` submitted by **Send Route to Trucks**.

---

## 5. Verification & Test Results

Executed locally against `.venv` (Django 6.1.4):

```bash
.venv/bin/python siklab_aio/manage.py makemigrations dashboard
.venv/bin/python siklab_aio/manage.py migrate
.venv/bin/python siklab_aio/manage.py seed_dashboard
.venv/bin/python siklab_aio/manage.py test dashboard -v 2
```

### Observed Output
- `migrate`: `Applying dashboard.0001_initial... OK`
- `seed_dashboard`: `Seeded dashboard SQLite data: 3 incidents (3 new), 12 fleet units (12 new), 6 CCTV sensors (6 new).`
- `test dashboard -v 2`: **19 / 19 tests passed** (`OK`, 0 failures, 0 warnings):
  - `DashboardViewTests`: 3 passed (including all 17 static/Figma SVG assets).
  - `DashboardAuthTests`: 10 passed (seeding, username/email login, session expiry, protection, safe redirects, logout).
  - `DashboardOperationsTests`: 6 passed (`seed_dashboard` idempotency, KPI rendering, route map defaults & detail, persistent dispatch unit allocation, persistent route transmission, sensors/units & unit recall).

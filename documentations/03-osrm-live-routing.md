# 03 — Live OSRM Road Routing (Keyless Live Polylines, ETAs & Turn-by-Turn)

**Date:** December 9, 2026  
**Routing Endpoint:** `https://router.project-osrm.org` (Public OSRM — zero API key required)  
**Architecture Alignment:** Matches Q6 in `docs/siklab_aio_architecture_parent_grilled_spec.md` (*Offline baseline + non-blocking OSRM/ORS road polylines & ETA*).

---

## 1. Progress Summary & Context

Previously, both Leaflet maps rendered seeded 4–5 point straight-line polylines and static turn-by-turn steps stored in SQLite. To provide real road-hugging routes, accurate driving distances, live ETAs, and real street names without requiring paid or signup-gated API keys during development, we integrated the public **OSRM** routing engine behind a non-blocking Django API endpoint.

---

## 2. What Changed

| File | Action | Description |
| :--- | :--- | :--- |
| `siklab_aio/dashboard/routing.py` | Added | Created `fetch_live_osrm_routes()` calling OSRM (`overview=full&geometries=geojson&steps=true&alternatives=true`) using Python's stdlib `urllib.request`, swapping `[lng, lat]` GeoJSON coordinates to Leaflet `[lat, lng]`, extracting street-level turn-by-turn steps, caching results in memory for 5 minutes, and falling back cleanly to SQLite/Haversine offline data on timeout/error. |
| `siklab_aio/dashboard/views.py` & `urls.py` | Modified | Added `@login_required` `GET /dashboard/api/routes/<str:code>/` (`dashboard:live_route_api`) supporting `?refresh=1` to bypass the cache on demand. |
| `siklab_aio/dashboard/templates/dashboard/dashboard.html` | Modified | Switched map default to full-color OpenStreetMap street tiles centered on **Lipa City, Batangas**, added **Street / Satellite (Esri) / Dark** layer switcher, bundled Leaflet 1.9.4 locally (`vendor/leaflet/`), added Google-Maps-style route casings + `OSRM LIVE` badge, and enabled scroll-zoom/pan. |
| `siklab_aio/dashboard/templates/dashboard/route_map.html` | Modified | Added **Street / Satellite / Dark** map switcher, `OSRM LIVE` badge + `Refresh` button, real OSRM road polylines for **AI Bypass** & **Direct**, and live street-level **Turn-by-Turn** rendering. |
| `siklab_aio/dashboard/management/commands/seed_dashboard.py` | Modified | Updated seeded incidents and BFP HQ coordinates to real **Lipa City, Batangas** landmarks (BFP Lipa Central, Ayala Hwy / Brgy. Marawoy near SM City Lipa, Morada St. / Brgy. 7 Poblacion, and J.P. Laurel Hwy / Mataas na Lupa near NU Lipa). |
| `siklab_aio/dashboard/tests.py` | Modified | Added `OsrmLiveRoutingTests` (3 new tests) bringing total coverage to 22 passing tests. |

---

## 3. Why Each Change Was Necessary

1. **Zero-Friction Live Routing (No API Key):** Public OSRM requires no account or secret keys in `.env`, so every teammate immediately gets real OpenStreetMap road geometry after pulling the branch.
2. **Non-Blocking Async Fetch Pattern:** Pages render immediately from SQLite (zero server-side blocking), then fetch `/dashboard/api/routes/<code>/` asynchronously. If OSRM is unreachable or slow (>3.5s timeout), the UI cleanly displays `OFFLINE FALLBACK` and keeps the seeded SQLite route usable.
3. **5-Minute TTL Caching:** Prevents redundant requests against the public OSRM demo server while switching between incidents or refreshing the page, while the **Refresh** button allows forcing a fresh lookup (`?refresh=1`).

---

## 4. Verification & Test Results

- **Live OSRM Smoke Test (`INC-411`, Station 04 → Pine Ridge Alley):**
  - Source: `OSRM_LIVE`
  - Distance: `2.02 km` · ETA: `04m 26s`
  - Polyline points: `109` real road coordinates · Turn-by-turn steps: `6`
- **Automated Test Suite (`.venv/bin/python siklab_aio/manage.py test dashboard -v 2`):**
  - **22 / 22 tests passed (`OK`)**, including mocked OSRM GeoJSON/step parsing, auth protection on `/dashboard/api/routes/<code>/`, and offline fallback resilience.

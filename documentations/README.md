# SIKLAB.AIO Development Progress Documentations

This folder records the chronological engineering progress of the SIKLAB.AIO web application—documenting **what changed**, **why each change was necessary**, **how it was built**, and **how to verify it locally**.

## Progress Log Index

| Entry | Milestone | Status | Summary |
| :--- | :--- | :--- | :--- |
| **[01 — Simple SQLite Authentication](01-sqlite-authentication.md)** | Local Login & Dashboard Redirect | Completed | Wired Django's built-in `User` model on SQLite (`db.sqlite3`), created the repeatable `seed_admin` (`admin`/`admin`) command, connected the Operator Sign In form, added a protected `/dashboard/` placeholder, and verified with 13 automated tests. |
| **[02 — Dispatch Dashboard & Route Access Map](02-dashboard-and-dispatch-screens.md)** | Figma Wireframe Implementation + SQLite Operations | Completed | Implemented both Figma screens (**Dispatch Dashboard** `#17:988` and **Route & Access Map** `#17:1275`) plus working **Sensors** and **Units** views, backed by SQLite models (`Incident`, `FireUnit`, `CameraSensor`, `DispatchEvent`), interactive dark Leaflet maps with offline SVG fallback, Figma SVG icons, and 19 passing tests. |
| **[03 — Live OSRM Road Routing](03-osrm-live-routing.md)** | Keyless Live Road Polylines & Turn-by-Turn ETAs | Completed | Integrated non-blocking public OSRM (`router.project-osrm.org`) routing with 5-minute TTL caching and offline fallback, wired live street-hugging GeoJSON polylines and turn-by-turn steps into both Leaflet maps, and verified with 22 passing tests + live OSRM smoke check. |

## Quick Local Setup (For Teammates)

Because `siklab_aio/db.sqlite3` is gitignored, run these commands once after pulling the latest branch:

```bash
# 1. Activate your virtual environment
# bash/zsh:
source .venv/bin/activate
# fish:
source .venv/bin/activate.fish

# 2. Install Django (if not already installed)
pip install django

# 3. Apply migrations and seed both the admin account and dashboard data
python siklab_aio/manage.py migrate
python siklab_aio/manage.py seed_admin
python siklab_aio/manage.py seed_dashboard

# 4. Run the test suite
python siklab_aio/manage.py test dashboard -v 2

# 5. Start the local development server
python siklab_aio/manage.py runserver
```

### Local App Routes & Placeholder Credentials
- **Username:** `admin` · **Email:** `admin@siklab.aio` · **Passcode:** `admin`
- **Landing Page:** `http://127.0.0.1:8000/`
- **Operator Login:** `http://127.0.0.1:8000/login/`
- **Dispatch Dashboard (Overview):** `http://127.0.0.1:8000/dashboard/`
- **Route & Access Map (Incidents):** `http://127.0.0.1:8000/dashboard/routes/`
- **CCTV Sensors:** `http://127.0.0.1:8000/dashboard/sensors/`
- **Fleet Units:** `http://127.0.0.1:8000/dashboard/units/`
- **Django Admin:** `http://127.0.0.1:8000/admin/`

> **Security Note:** The `admin` / `admin` credentials are strictly for local development and dashboard testing. Never reuse them in staging or production deployments.

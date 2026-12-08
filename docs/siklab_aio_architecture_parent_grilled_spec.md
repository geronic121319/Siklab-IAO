# SIKLAB.AIO — System Architecture, Module Specification & Implementation Roadmap

**Document Status:** Baseline Architecture Spec (Post-Grilling Lock-In, Q1–Q10)  
**Date:** December 5, 2026  
**Target Scope (v1):** Province of Batangas, Philippines (5 cities, 29 municipalities, barangays)  
**Baseline Codebase:** Django 6.1.3 (`siklab_aio/`)  
**Related Docs to Sync:** `docs/01-SRS-System-Requirements.md`, `docs/02-SDD-Architecture-and-Design.md`

## 1. Executive Summary & Fixed Constraints

SIKLAB.AIO is a fire-incident reporting, offline edge-CCTV alert ingestion, situational-awareness, and Bureau of Fire Protection (BFP) command-and-dispatch platform scoped initially to the **Province of Batangas**. The architecture is designed around intermittent Philippine cellular and DSL connectivity, strict role-scoped access across BFP command tiers, stateless cloud deployment on **Google Cloud Run**, and clean integration seams for an external spatio-temporal Edge-AI pipeline.

### Fixed Platform Constraints
- **Backend & Database:** Django 6.1.3 (Python) with PostgreSQL (replacing the scaffolded SQLite database and empty `dashboard` template app).
- **Client Ecosystem:**
  - **BFP Command & Facility Custodians:** Decoupled React (Vite) Single-Page Application (SPA) with Leaflet/MapLibre GIS visualization.
  - **Citizens / Bystanders:** Dedicated native Android application requiring registered backend accounts.
  - **Edge CCTV Nodes:** Offline local inference devices co-located with facility NVR/DVR hardware (zero 24/7 RTSP video streaming to the central server).
- **ML Pipeline Boundary:** Model training and inference internals are intentionally excluded from `siklab-platform`; the backend exposes a versioned, nullable REST integration seam designed for spatio-temporal, material-aware Heat Release Rate (HRR) and fire-spread inference payloads.
- **Network Resilience:** Emergency alert delivery must succeed over degraded connections using a two-phase pattern: lightweight Phase 1 JSON ingestion (~1–2 KB) followed by asynchronous Phase 2 compressed media upload.

## 2. Architecture Decision Log (Q1–Q10)

| ID | Architectural Domain | Locked-In Decision | Key Rationale |
| :--- | :--- | :--- | :--- |
| **Q1** | Web Command Dashboard | Decoupled React (Vite) SPA + Leaflet/MapLibre | Clean separation from Django API; shared REST backend for Web, Android, and Edge. |
| **Q2 / Q2b** | Roles, Accounts & Edge Auth | 5 Human Roles + Per-Node Revocable Edge API Keys | Distinct human RBAC hierarchy; machine keys prevent exposing custodian credentials on edge boxes. |
| **Q3** | Batangas GIS Engine | Plain PostgreSQL (`lat`/`lng`) + Python `shapely` | Offline Batangas geofencing & point-in-polygon LGU/barangay lookup without PostGIS/GDAL overhead. |
| **Q4** | Realtime Alerting & Push | SSE (with short-polling fallback) on Web + FCM on Android | Standard HTTP/WSGI (no Redis/ASGI overhead), resilient auto-reconnect, reliable background Android push. |
| **Q5** | Weather & Fire Behavior | Non-blocking Open-Meteo + rule-based `shapely` downwind advisory cone | Situational-awareness map layer strictly decoupled from BFP alarm escalation; clean ML/HRR seam. |
| **Q6** | Station Routing & ETA | Offline LGU-constrained Haversine baseline + non-blocking OSRM/ORS | Instant offline fallback with realistic road distance, ETA, and Leaflet-compatible polylines. |
| **Q7a** | Django API Framework | Django REST Framework (DRF) + `drf-spectacular` (OpenAPI 3) | Mature auth/RBAC/filtering ecosystem and auto-generated OpenAPI contract for React & Android. |
| **Q7b** | Human Auth & Isolation | Unified `SimpleJWT` + Django-Layer RBAC & `.for_user(user)` QuerySets | One human auth stack across Web & Android; avoids Postgres RLS pooling/migration tax in v1. |
| **Q7c** | Backend Module Map | 7 Domain-Aligned Modular Django Apps (Modular Monolith) | Clear single-responsibility boundaries mapping 1-to-1 to roadmap tickets and future evolution. |
| **Q8** | Android Upload & Media Storage | Two-Phase JSON + `WorkManager` retry queue + `django-storages` (GCS/R2) | Stateless Cloud Run compatibility via GCS Service Account; emergency GPS never stalls behind photos. |
| **Q9** | BFP Dispatch & Escalation | Multi-Station `DispatchAssignment` + `Apparatus` Fleet Registry + Immutable `DISPATCH_LOG` | In-depth equipment visibility on dispatch; supports bidirectional alarm escalation and manual de-escalation; foundational & extensible while BFP SOPs finalize. |
| **Q10** | Repo & Deployment Topology | Hybrid 3-Repo Split (`siklab-platform`, `siklab-android`, `siklab-edge-ml`) + Docker Compose / Cloud Run | Keeps ML weights and Android Gradle isolated while keeping Django, React, and `docs/` in lockstep. |

## 3. High-Level System Architecture

```mermaid
flowchart LR
    subgraph Clients["End-Clients & Edge Devices"]
        A["Native Android App (siklab-android)"]
        E["Offline Edge CCTV Node (siklab-edge-ml)"]
        W["React + MapLibre Command SPA (Firebase / Cloudflare Pages)"]
    end

    subgraph GCP["Production Platform (Google Cloud)"]
        API["Django 6 + DRF API (Google Cloud Run)"]
        DB[("PostgreSQL (Cloud SQL / Managed)")]
        GCS[("Google Cloud Storage (Compressed Media)")]
    end

    subgraph External["Non-Blocking External Services"]
        OM["Open-Meteo API (Weather Telemetry)"]
        OSRM["OSRM / OpenRouteService (Road ETA & Polylines)"]
        FCM["Firebase Cloud Messaging (Android Push)"]
    end

    A -->|"JWT + Phase 1 JSON / WorkManager Phase 2 Media"| API
    E -->|"Edge API Key + Phase 1 JSON / Phase 2 Media / Heartbeat"| API
    W <-->|"JWT + REST + Fetch-SSE / Polling Fallback"| API

    API <--> DB
    API <-->|"django-storages (Signed URLs)"| GCS
    API -.->|"Non-blocking"| OM
    API -.->|"Non-blocking"| OSRM
    API -->|"Status Push"| FCM
    FCM --> A
```

### Core End-to-End Ingestion & Dispatch Flows

1. **Offline Edge CCTV Alert Flow (Two-Phase)**
   - Local edge hardware runs spatio-temporal fire/HRR inference next to the NVR/DVR.
   - **Phase 1 (~1–2 KB JSON):** Edge node sends `POST /api/v1/incidents/edge-alert/` authenticated with its revocable `X-Edge-Api-Key` and a client-generated `idempotency_key`. Django validates camera ownership, geofences coordinates via `shapely`, creates the `Incident` (with `edge_assessment` JSON seam), resolves the Batangas LGU/barangay, ranks candidate BFP stations via offline Haversine, and immediately publishes to the Web SSE feed.
   - **Non-Blocking Enrichment:** Django triggers Open-Meteo weather snapshot + `shapely` downwind advisory cone and OSRM/ORS road ETA/polylines for the top 3 candidate stations without blocking Phase 1 acknowledgment.
   - **Phase 2 (Async Media):** Edge node uploads a compressed JPEG snapshot or short clip via `POST /api/v1/incidents/{id}/media/`, stored directly in GCS via `django-storages`.

2. **Android Citizen Report Flow (Two-Phase + Offline Queue)**
   - Authenticated `citizen_reporter` submits an incident. Android `WorkManager` guarantees delivery:
   - **Phase 1:** Sends ~1–2 KB JSON (`lat`, `lng`, notes, `idempotency_key`). If offline, `WorkManager` retries automatically when signal returns without creating duplicates.
   - **Phase 2:** Compresses photo/clip on-device and uploads to `POST /api/v1/incidents/{id}/media/` in the background.
   - **Status Feedback:** When BFP transitions the incident (`VERIFIED` → `DISPATCHED` → `FIRE_OUT`), `notifications` sends an FCM push to the reporter's registered Android device token(s).

3. **BFP Command Verification, Apparatus Dispatch & Bidirectional Alarm Control**
   - `station_officer`, `city_municipal_marshal`, or `provincial_marshal` reviews the incident, downwind weather advisory cone, candidate station ETAs, and attached media on the React Command Dashboard.
   - Officer/Marshal creates one or more `DispatchAssignment` records linking primary and reinforcing BFP stations along with specific `Apparatus` units (pumper, tanker, aerial, rescue).
   - Authorized marshals can **escalate or manually de-escalate** `Incident.alarm_level` at any time. Every lifecycle change, apparatus assignment/release, and alarm escalation/de-escalation appends a new **immutable** row to `DISPATCH_LOG`.

## 4. Repository & Deployment Topology

### Hybrid 3-Repo Split

| Repository | Contents | Primary Stack | Deployment Target |
| :--- | :--- | :--- | :--- |
| **`siklab-platform`** | `backend/` (Django API), `web/` (React SPA), `docs/` (`01-SRS`, `02-SDD`, specs, `openapi.yaml`), `docker-compose.yml` | Python 3.12+, Django 6.1.3, DRF, React, Vite, Leaflet/MapLibre | `backend/` → Google Cloud Run; `web/` → Firebase Hosting / Cloudflare Pages |
| **`siklab-android`** | Self-contained Android Studio / Gradle project | Kotlin/Java, Retrofit/Ktor, `WorkManager`, FCM, EncryptedSharedPreferences | Android APK / Google Play Internal Testing |
| **`siklab-edge-ml`** | Spatio-temporal ML training pipeline, edge inference runtime, lightweight REST/retry alert client | Python, Edge Runtime (ONNX/PyTorch), HTTP client | On-premise facility edge device (co-located with CCTV NVR/DVR) |

### `siklab-platform` Directory Structure

```text
siklab-platform/
├── backend/                     # Pure Django + DRF REST API (existing siklab_aio/ project)
│   ├── manage.py
│   ├── Dockerfile               # Multi-stage Cloud Run image (excludes web/, docs/)
│   ├── .dockerignore
│   ├── config/                  # settings (base/local/prod), urls, wsgi
│   └── apps/
│       ├── accounts/
│       ├── gis_batangas/
│       ├── stations/
│       ├── facilities_edge/
│       ├── incidents/
│       ├── weather/
│       └── notifications/
├── web/                         # Decoupled React (Vite) SPA — NEVER inside Django templates
│   ├── package.json
│   ├── vite.config.ts           # Proxies /api/* to localhost:8000 in local dev
│   ├── index.html
│   └── src/
├── docs/
│   ├── 01-SRS-System-Requirements.md
│   ├── 02-SDD-Architecture-and-Design.md
│   ├── architecture-module-spec.md
│   └── openapi.yaml             # Exported via drf-spectacular for Android & Edge sync
└── docker-compose.yml           # Local dev: PostgreSQL + Django + Vite (+ optional MinIO)
```

### Cloud Run Production Considerations
- **Stateless Media Storage:** Cloud Run's local filesystem is ephemeral. `django-storages[google]` connects directly to a **Google Cloud Storage (GCS)** bucket using Cloud Run's attached Service Account (zero static keys in prod) and serves private incident photos/clips via short-lived signed URLs. Local development toggles `STORAGES` to local `FileSystemStorage` (or MinIO) via environment variable.
- **SSE on Cloud Run:** Because Cloud Run bills per active request duration and enforces a maximum request timeout, the `notifications` SSE endpoint enforces a bounded connection TTL (e.g., 60–120 seconds with `retry:` header) and supports seamless fallback to conditional short polling (`GET /api/v1/incidents/?updated_after=<iso_timestamp>`).
- **Database:** Cloud SQL for PostgreSQL (or managed PostgreSQL such as Neon/Supabase for thesis/pilot cost control), with plain `DoubleField`/`DecimalField` coordinates (no PostGIS extension required).

## 5. Backend Module Specifications (7 Modular Django Apps)

### 5.1 `accounts` — Identity, Roles, JWT Auth & Device Registry
- **Responsibility:** Custom `User` model, 5-role RBAC hierarchy, organizational scoping (LGU, station, or facility binding), `SimpleJWT` login/refresh/rotation, and Android FCM device token registration.
- **Core Models:**
  - `User`: `id` (UUID), `email` (unique login), `full_name`, `phone_number`, `role` (`provincial_marshal`, `city_municipal_marshal`, `station_officer`, `facility_custodian`, `citizen_reporter`), `assigned_lgu_code` (nullable, Batangas PSGC/LGU code), `assigned_station` (FK → `stations.FireStation`, nullable), `assigned_facility` (FK → `facilities_edge.Facility`, nullable), `is_active`, `created_at`.
  - `DeviceToken`: `user` (FK), `fcm_token` (unique), `platform` (`ANDROID`), `is_active`, `last_seen_at`.
- **Key Endpoints:**
  - `POST /api/v1/auth/register/` (citizen self-registration)
  - `POST /api/v1/auth/token/` & `POST /api/v1/auth/token/refresh/` (`SimpleJWT`)
  - `GET /api/v1/auth/me/` (profile + role + scope metadata for React/Android)
  - `POST /api/v1/auth/devices/` & `DELETE /api/v1/auth/devices/{id}/` (FCM token lifecycle)
- **RBAC Enforcement:** Shared `RoleScopedViewSet` base class and `.for_user(user)` QuerySet managers enforced across all domain apps.

### 5.2 `gis_batangas` — Offline Spatial Engine, Geofencing & Routing
- **Responsibility:** Loads Batangas province, 34 LGU (5 cities + 29 municipalities), and barangay GeoJSON polygons into memory at startup using `shapely` (`STRtree` spatial index); validates coordinates, resolves jurisdictions offline, and orchestrates Haversine + non-blocking OSRM/ORS road routing.
- **Core Components & Models:**
  - `BatangasLGU` (seeded reference table): `lgu_code` (PSGC), `name`, `lgu_type` (`CITY` | `MUNICIPALITY`), `centroid_lat`, `centroid_lng`.
  - `SpatialResolverService` (in-memory `shapely`):
    - `is_within_batangas(lat, lng) -> bool`
    - `resolve_jurisdiction(lat, lng) -> {lgu_code, lgu_name, barangay_name}`
    - `rank_candidate_stations(lat, lng, lgu_code, limit=3)` (LGU-first Haversine baseline + adjacent LGU fallback for reinforcement)
  - `RoadRoutingService` (non-blocking OSRM / OpenRouteService client): fetches driving distance (km), ETA (seconds), and GeoJSON route polyline for top candidate stations with strict timeout (e.g., 3s) and graceful fallback to offline Haversine.
- **Key Endpoints:**
  - `GET /api/v1/gis/batangas/boundaries/` (simplified GeoJSON for React map overlays)
  - `POST /api/v1/gis/resolve/` (utility check for custodian CCTV pin placement & Android geofence validation)

### 5.3 `stations` — BFP Fire Stations & Apparatus Fleet Registry
- **Responsibility:** Manages Batangas BFP fire stations/substations and the individual `Apparatus` fleet registry so marshals have in-depth equipment visibility during dispatch and escalation.
- **Core Models:**
  - `FireStation`: `id` (UUID), `name`, `station_type` (`MAIN` | `SUB_STATION`), `lgu` (FK → `gis_batangas.BatangasLGU`), `address`, `lat`, `lng`, `contact_number`, `is_active`.
  - `Apparatus` *(foundational & extensible per Q9)*: `id` (UUID), `station` (FK → `FireStation`), `callsign`, `plate_number`, `apparatus_type` (extensible choices: `PUMPER`, `TANKER`, `AERIAL_LADDER`, `RESCUE`, `AMBULANCE`, `COMMAND`, `OTHER`), `water_capacity_liters` (nullable), `status` (`AVAILABLE`, `DISPATCHED`, `EN_ROUTE`, `ON_SCENE`, `MAINTENANCE`, `OUT_OF_SERVICE`), `equipment_specs` (JSONField for extensible BFP gear/hose/pump details), `updated_at`.
  - *Derived Availability:* Station `available_apparatus_count` is computed dynamically from `Apparatus` rows where `status = AVAILABLE` (zero counter drift).
- **Key Endpoints:**
  - `GET /api/v1/stations/` & `GET /api/v1/stations/{id}/` (includes derived apparatus availability)
  - `GET / POST / PATCH /api/v1/stations/{id}/apparatus/` (station/marshal apparatus management)

### 5.4 `facilities_edge` — Partner Facilities, CCTV Nodes & Edge API Keys
- **Responsibility:** Enables `facility_custodian` accounts to register partner facilities and CCTV edge nodes (geofenced within Batangas), issue/revoke per-node Edge API keys, and monitor camera liveness on the GIS map.
- **Core Models:**
  - `Facility`: `id` (UUID), `name`, `facility_type`, `lgu` (FK → `BatangasLGU`), `barangay`, `address`, `lat`, `lng`, `custodian` (FK → `accounts.User`).
  - `CameraNode`: `id` (UUID), `facility` (FK → `Facility`), `label`, `lat`, `lng`, `status` (`ONLINE`, `OFFLINE`, `DECOMMISSIONED`), `last_heartbeat_at`, `edge_software_version` (nullable).
  - `EdgeApiKey`: `id` (UUID), `camera_node` (FK → `CameraNode`), `key_prefix` (for UI identification), `key_hash` (PBKDF2/SHA-256 hashed secret; plaintext shown once at issuance), `is_revoked`, `created_by`, `created_at`, `revoked_at`, `last_used_at`.
- **Key Endpoints:**
  - `GET / POST / PATCH /api/v1/facilities/` & `/api/v1/cameras/` (scoped to custodian's facility or BFP command jurisdiction)
  - `POST /api/v1/cameras/{id}/api-keys/` & `POST /api/v1/cameras/{id}/api-keys/{key_id}/revoke/`
  - `POST /api/v1/cameras/{id}/heartbeat/` (authenticated via `EdgeApiKeyAuthentication`; lightweight ping updating `last_heartbeat_at` and `ONLINE` status; periodic check/query marks stale nodes `OFFLINE`).

### 5.5 `incidents` — Core Lifecycle, Ingestion, Dispatch & Immutable Audit Log
- **Responsibility:** Central orchestration module handling Phase 1 JSON ingestion (Android + Edge), Phase 2 media attachments, multi-station & apparatus dispatch assignments, bidirectional alarm escalation/de-escalation, the nullable ML/HRR seam, and the immutable `DISPATCH_LOG`.
- **Core Models:**
  - `Incident`:
    - Identity & Source: `id` (UUID), `idempotency_key` (unique nullable, prevents retry duplicates), `source_type` (`CITIZEN_ANDROID` | `EDGE_CCTV` | `MANUAL_BFP`), `reported_by` (FK → `User`, nullable), `camera_node` (FK → `CameraNode`, nullable).
    - Spatial: `lat`, `lng`, `lgu` (FK → `BatangasLGU`), `barangay_name`, `address_notes`, `is_outside_batangas` (flag).
    - Lifecycle & Alarm *(extensible for evolving BFP SOPs)*: `status` (`REPORTED`, `VERIFIED`, `DISPATCHED`, `UNDER_CONTROL`, `FIRE_OUT`, `FALSE_ALARM`, `CANCELLED`), `alarm_level` (`UNASSIGNED`, `FIRST_ALARM`, `SECOND_ALARM`, `THIRD_ALARM`, `FOURTH_ALARM`, `FIFTH_ALARM`, `TASK_FORCE_ALPHA`, `GENERAL_ALARM` — extensible lookup/text), `reported_at`, `verified_at`, `fire_out_at`, `updated_at`.
    - **ML / Edge Seam (Nullable JSONField):** `edge_assessment` — structured seam for `siklab-edge-ml` payloads (`model_version`, `confidence`, `detected_materials`, `estimated_hrr_kw`, `inferred_spread_rate`, `inference_timestamp`). Kept cleanly separate from `weather` and `alarm_level`.
  - `IncidentMedia`: `id` (UUID), `incident` (FK), `media_type` (`IMAGE` | `CLIP`), `file` (`FileField` backed by `django-storages` GCS/R2), `uploaded_by_user` (nullable), `uploaded_by_camera` (nullable), `file_size_bytes`, `uploaded_at`.
  - `DispatchAssignment`: `id` (UUID), `incident` (FK), `station` (FK → `FireStation`), `assignment_role` (`PRIMARY` | `REINFORCEMENT`), `status` (`ASSIGNED`, `EN_ROUTE`, `ON_SCENE`, `RELEASED`, `CANCELLED`), `route_distance_km` (nullable), `route_eta_seconds` (nullable), `route_source` (`OSRM` | `HAVERSINE`), `route_geojson` (nullable JSON), `assigned_by` (FK → `User`), `assigned_at`, `released_at`.
  - `DispatchApparatus` (join table): `assignment` (FK → `DispatchAssignment`), `apparatus` (FK → `stations.Apparatus`), `dispatched_at`, `released_at`.
  - `DispatchLog` **(Strict Append-Only / Immutable):** `id` (UUID), `incident` (FK), `actor` (FK → `User`, nullable for system/edge events), `action` (`INCIDENT_CREATED`, `STATUS_CHANGED`, `ALARM_CHANGED`, `STATION_ASSIGNED`, `STATION_RELEASED`, `APPARATUS_DISPATCHED`, `APPARATUS_RELEASED`, `MEDIA_ATTACHED`, `NOTE_ADDED`), `previous_value` (JSONField, nullable), `new_value` (JSONField, nullable), `reason` (text, optional — captured on manual alarm escalation or **de-escalation**), `metadata` (JSONField for future BFP SOP fields), `created_at`. Model enforces no `update()`/`delete()` at application/service layer.
- **Key Endpoints:**
  - `POST /api/v1/incidents/edge-alert/` (Phase 1 Edge JSON, `EdgeApiKeyAuthentication`)
  - `POST /api/v1/incidents/citizen-report/` (Phase 1 Android JSON, `SimpleJWT` + `citizen_reporter`)
  - `POST /api/v1/incidents/{id}/media/` (Phase 2 compressed media upload for Edge or Android)
  - `GET /api/v1/incidents/` (role-scoped, filterable by `status`, `alarm_level`, `lgu`, `updated_after`)
  - `PATCH /api/v1/incidents/{id}/status/` & `PATCH /api/v1/incidents/{id}/alarm/` (supports both escalation and manual de-escalation; appends `DISPATCH_LOG`)
  - `POST /api/v1/incidents/{id}/dispatches/` & `PATCH /api/v1/incidents/{id}/dispatches/{dispatch_id}/` (assign/update/release stations and specific `Apparatus` units)
  - `GET /api/v1/incidents/{id}/logs/` (read-only immutable `DISPATCH_LOG` timeline)

### 5.6 `weather` — Non-Blocking Open-Meteo Telemetry & Downwind Advisory Cone
- **Responsibility:** Fetches current wind speed, wind direction, temperature, and relative humidity from Open-Meteo on incident creation (non-blocking with short timeout/fallback) and generates a rule-based `shapely` downwind advisory cone GeoJSON for the React GIS map.
- **Domain Boundary:** Strictly an **advisory situational-awareness layer** for BFP officers; never auto-triggers or alters `Incident.alarm_level`.
- **Core Models:**
  - `IncidentWeatherSnapshot`: `id` (UUID), `incident` (FK), `wind_speed_kmh`, `wind_direction_deg`, `temperature_c`, `relative_humidity_pct`, `advisory_cone_geojson` (JSONField — `shapely` wind-aligned sector polygon), `fetched_at`, `source` (`OPEN_METEO`).
- **Key Endpoints:**
  - `GET /api/v1/incidents/{id}/weather/` (latest snapshot + GeoJSON cone)
  - `POST /api/v1/incidents/{id}/weather/refresh/` (manual officer refresh during prolonged incidents)

### 5.7 `notifications` — Web SSE Stream & Android FCM Dispatcher
- **Responsibility:** Pushes live incident/dispatch updates to the React Command Dashboard via SSE (with polling fallback) and sends background push notifications to Android reporters via Firebase Cloud Messaging (FCM).
- **Core Mechanisms:**
  - **Web SSE Endpoint:** `GET /api/v1/notifications/stream/` (authenticated via `fetch`-based SSE Bearer JWT; role-scoped so marshals/officers/custodians only receive events within their authorized jurisdiction/facility; bounded connection lifetime for Cloud Run compatibility).
  - **Polling Fallback:** React falls back automatically to `GET /api/v1/incidents/?updated_after=<timestamp>` every 5–10s if SSE disconnects or times out.
  - **Android FCM Dispatcher:** Triggered on citizen-visible lifecycle transitions (`VERIFIED`, `DISPATCHED`, `UNDER_CONTROL`, `FIRE_OUT`, `FALSE_ALARM`); degrades gracefully if FCM credentials are absent in local dev.

## 6. Cross-Cutting Security & RBAC Matrix

| Role / Principal | Auth Method | Incidents & Logs Scope | Stations & Apparatus Scope | Facilities & Cameras Scope | Alarm Escalation / De-escalation |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`provincial_marshal`** | `SimpleJWT` | All Batangas incidents (R/W) | All Batangas stations & apparatus (R/W) | Read all facilities/heartbeats | Full (escalate & de-escalate) |
| **`city_municipal_marshal`** | `SimpleJWT` | Assigned Batangas LGU incidents (R/W) | Stations & apparatus in assigned LGU (R/W) | Read facilities in assigned LGU | Full within assigned LGU |
| **`station_officer`** | `SimpleJWT` | Assigned station & LGU incidents (R/W) | Own station & apparatus (R/W); read neighboring availability | Read facilities in station LGU | Verify / dispatch / status updates *(exact alarm rights configurable as BFP SOPs finalize)* |
| **`facility_custodian`** | `SimpleJWT` | Read-only alerts from own facility's cameras | None | Full CRUD on own facility, cameras & Edge API keys | None |
| **`citizen_reporter`** | `SimpleJWT` | Create own reports; read own report status/media | None | None | None |
| **Edge CCTV Node** | `X-Edge-Api-Key` (hashed) | Phase 1 edge-alert + Phase 2 media for own alerts only | None | Own camera heartbeat only | None |

## 7. Phased Implementation Roadmap

### Phase 0 — Repository Restructure, Tooling & Baseline Setup
- Establish the Hybrid 3-Repo Split (`siklab-platform`, `siklab-android`, `siklab-edge-ml`).
- Migrate `siklab_aio/` into `siklab-platform/backend/`, replace SQLite with PostgreSQL via `docker-compose.yml`, install DRF, `SimpleJWT`, `drf-spectacular`, `django-filter`, `django-cors-headers`, `shapely`, and `django-storages`.
- Scaffold `siklab-platform/web/` (React + Vite + Leaflet/MapLibre) with `/api/*` dev proxy and `.dockerignore` / `.gitignore` boundaries.
- **Exit Criteria:** `docker compose up` boots PostgreSQL + Django API (`/api/schema/swagger-ui/`) + React Vite SPA locally.

### Phase 1 — Core Identity, Batangas GIS & Stations/Apparatus Foundation
- Implement `accounts` (5 roles, `SimpleJWT`, `RoleScopedViewSet`, `.for_user(user)` isolation test suite).
- Load Batangas province/LGU/barangay GeoJSON into `gis_batangas` with `shapely` geofencing and jurisdiction lookup.
- Implement `stations` (`FireStation` + `Apparatus` fleet registry + derived availability) and seed initial Batangas BFP stations.
- **Exit Criteria:** Automated pytest suite verifies strict role isolation across all 5 roles and accurate point-in-polygon LGU/barangay resolution across Batangas coordinates (including Taal Lake / Batangas Bay edge cases).

### Phase 2 — Two-Phase Ingestion (Edge CCTV & Android) + Cloud Media Storage
- Implement `facilities_edge` (`Facility`, `CameraNode`, hashed revocable `EdgeApiKey`, heartbeat endpoint + `ONLINE`/`OFFLINE` liveness).
- Implement `incidents` Phase 1 ingestion (`edge-alert` with `edge_assessment` ML/HRR seam + `citizen-report`), `idempotency_key` deduplication, and Phase 2 media upload backed by `django-storages` (local/MinIO in dev, GCS in prod).
- Export versioned `docs/openapi.yaml` so `siklab-android` (`WorkManager` two-phase client) and `siklab-edge-ml` (edge alert client) can build against a frozen API contract.
- **Exit Criteria:** Simulated edge node and Android client complete Phase 1 JSON + Phase 2 media uploads with duplicate-retry idempotency verified.

### Phase 3 — Dispatch, Bidirectional Alarm Control, Weather & Road Routing
- Implement multi-station `DispatchAssignment`, `DispatchApparatus` assignment/release, bidirectional alarm escalation/de-escalation, and strict append-only `DISPATCH_LOG`.
- Implement `gis_batangas` non-blocking OSRM/ORS routing with offline Haversine fallback.
- Implement `weather` non-blocking Open-Meteo snapshots and `shapely` downwind advisory cone generation.
- **Exit Criteria:** End-to-end API flow verifies multi-station dispatch with apparatus state updates, alarm escalation + manual de-escalation logged immutably, and graceful degradation when Open-Meteo/OSRM time out.

### Phase 4 — Realtime Notifications & React Command Dashboard
- Implement `notifications` (Cloud Run-tuned `fetch`-SSE stream + polling fallback + Android FCM push dispatcher).
- Build React Command Dashboard views: Batangas GIS map (incidents, camera heartbeats, downwind advisory cones, station route polylines), incident verification/dispatch drawer (apparatus selection + alarm escalation/de-escalation + immutable timeline), and Custodian Portal (facility/camera registration + API key management).
- **Exit Criteria:** Live incident from Android or Edge simulator appears on the React Command Map in real time, officer dispatches apparatus, and Android receives FCM status update.

### Phase 5 — Cloud Run Deployment, Hardening & Documentation Sync
- Deploy `backend/` to Google Cloud Run + managed PostgreSQL + GCS bucket; deploy `web/` to Firebase Hosting or Cloudflare Pages.
- Run load/intermittent-network simulations (throttled 3G/packet loss) across Android `WorkManager` and Edge retry clients.
- Sync all finalized architectural decisions (Q1–Q10) back into `docs/01-SRS-System-Requirements.md` and `docs/02-SDD-Architecture-and-Design.md`.
- **Exit Criteria:** Live staging deployment on Cloud Run serving React SPA, Android APK, and Edge test harness; SRS/SDD updated to match v1 reality.

## 8. Open Domain Items (Pending BFP Alignment)

Because domain-specific BFP operational requirements are still being finalized between the software team and BFP Batangas, the following areas are intentionally kept configurable in v1 and should be revisited before locking strict business rules:
1. **Alarm Escalation & De-escalation Permissions:** Exact role boundary between `station_officer`, `city_municipal_marshal`, and `provincial_marshal` for raising/lowering specific alarm tiers (e.g., 1st vs. 2nd/3rd Alarm vs. Task Force).
2. **Apparatus Taxonomy & Required Specs:** Final list of BFP apparatus categories and mandatory equipment attributes in `Apparatus.equipment_specs` (e.g., tank capacity, pump GPM, breathing apparatus count).
3. **Inter-LGU Reinforcement Protocol:** Whether `city_municipal_marshal` can directly request/dispatch apparatus from neighboring Batangas LGUs or must route cross-LGU reinforcements through `provincial_marshal`.
4. **Incident Closure & Post-Incident Report Fields:** Mandatory fields required by BFP before transitioning an incident to `FIRE_OUT` or `FALSE_ALARM` (captured cleanly via `DispatchLog.metadata` until finalized).

# Agile Scrum Backlog & 8-Week (2-Month) Sprint Plan
## SIKLAB.AIO — Software Engineering 2 Project Roadmap

---

## 1. Agile Scrum Team Structure (4-Member Flexible Role Tracks)

Because team member role assignments are finalized per sprint, the 4 core engineering tracks below include `[TBD]` owner slots for **Fegalan, Jeff Sebastian C.**, **Geron, Irwin Huey C.**, **Sebolino, Alfonso Vianney**, and **Zapico, John Abrahm**:

| Role Track | Scrum Responsibility | Primary Technical Ownership | Assigned Member |
| :--- | :--- | :--- | :---: |
| **Track A: AI & Visual Calorimetry Lead** | Product Owner (PO) | Stage 1 (`YOLOv8` flame/smoke ROI detector), Stage 2 (`MobileNetV3-GRU` temporal calorimetry & HRR estimation), AI evaluation benchmarks | `[TBD]` |
| **Track B: Backend, Database & Weather API Lead** | Scrum Master (SM) | Django 5 REST API, PostgreSQL 16 ERD migrations, Row-Level Security (RLS), Open-Meteo Philippines Weather & Fire Behavior Engine | `[TBD]` |
| **Track C: BFP Philippines GIS & Command UI Lead** | Frontend Engineer | React + Vite BFP Command Center, Whole-Philippines interactive GIS Map (Leaflet/MapLibre), Weather HUD & Wind Spread Cone, 1st/2nd/3rd Alarm Console | `[TBD]` |
| **Track D: Web Reporter, CCTV Ingestion & QA Lead** | Integration & QA Engineer | Mobile-Responsive Web Citizen Fire Reporter (HTML5 Camera + GPS), LGU CCTV stream simulator, automated testing & BFP User Acceptance Testing (UAT) | `[TBD]` |

---

## 2. Scrum Ceremonies & Cadence (2-Month / 8-Week Schedule)

- **Total Duration**: **8 Weeks** divided into **4 Two-Week Sprints** (Sprint 1 to Sprint 4).
- **Sprint Planning**: First Monday of each 2-week sprint (select User Stories from Product Backlog into Sprint Backlog).
- **Weekly Standup / Sync**: Every Wednesday & Saturday (15 mins: *What I completed*, *What I am working on next*, *Any blockers*).
- **Sprint Review & Demo**: Second Friday of each sprint (demonstrate working software on `develop` branch).
- **Sprint Retrospective**: Immediately after Sprint Review (adjust velocity and assign roles for the next sprint).

```mermaid
flowchart LR
    S1["Sprint 1 (Weeks 1-2)<br/>SE2 Docs, Postgres ERD,<br/>Django API & Weather Engine"] --> S2["Sprint 2 (Weeks 3-4)<br/>YOLOv8 + MobileNetV3-GRU<br/>& BFP 1st/2nd/3rd Alarm Engine"]
    S2 --> S3["Sprint 3 (Weeks 5-6)<br/>Whole-Philippines GIS Map,<br/>Weather HUD & BFP Dashboard"]
    S3 --> S4["Sprint 4 (Weeks 7-8)<br/>Web Reporter, CCTV Simulator,<br/>QA Benchmarks & Final Defense"]
```

---

## 3. Product Backlog (Epics & Prioritized User Stories)

Story points use the Fibonacci scale (`1`, `2`, `3`, `5`, `8`).

### Epic 1: Core Backend, Database ERD & Philippines Weather Engine (`EPIC-BACKEND`)
| Story ID | User Story (As a... I want to... So that...) | Acceptance Criteria (Given / When / Then) | Story Points | Sprint |
| :---: | :--- | :--- | :---: | :---: |
| **`US-01`** | **As a** Backend Engineer, **I want to** expand the PostgreSQL schema to include `BFPStation`, `CCTVCamera`, `Incident`, `IncidentWeatherSnapshot`, `AIInferenceLog`, and `DispatchLog` with Row-Level Security, **so that** all BFP and LGU entities are relationally stored and protected. | **Given** a fresh PostgreSQL/SQLite instance, **When** `python manage.py migrate` runs, **Then** all 6 tables and RLS policies for `dispatcher` vs `reporter` are created without error. | `5` | **Sprint 1** |
| **`US-02`** | **As a** BFP Dispatcher, **I want** every incoming fire report to automatically resolve the nearest BFP Fire Station using geodesic coordinates, **so that** the right LGU station is alerted immediately. | **Given** registered BFP stations in the database, **When** an incident is created at `(lat, lng)`, **Then** the system computes the Haversine distance and links `nearest_station_id` and `distance_to_station_km`. | `3` | **Sprint 1** |
| **`US-03`** | **As a** BFP Dispatcher, **I want** the system to fetch real-time Philippine weather telemetry (Temperature, Humidity, Wind Speed, Wind Direction, Rainfall) at any incident or LGU coordinate, **so that** I know how weather will affect fire behavior. | **Given** valid Philippine coordinates `(lat, lng)`, **When** `/api/v1/weather/live/` or incident creation is triggered, **Then** the backend fetches live weather, calculates `spread_bearing_deg` and `weather_risk_level` (`NORMAL`, `ELEVATED`, `SEVERE`), and stores an `IncidentWeatherSnapshot`. | `5` | **Sprint 1** |
| **`US-04`** | **As an** LGU Administrator, **I want** REST API endpoints to seed and manage Philippine BFP stations and LGU CCTV camera nodes, **so that** the GIS map displays real station and camera locations across the Philippines. | **Given** `/api/v1/stations/` and `/api/v1/cameras/`, **When** `GET` or `POST` is called, **Then** JSON lists of Philippine BFP stations and LGU CCTV nodes are returned with accurate coordinates. | `3` | **Sprint 1** |

### Epic 2: Two-Stage AI Visual Calorimetry & BFP Alarm Classifier (`EPIC-AI`)
| Story ID | User Story (As a... I want to... So that...) | Acceptance Criteria (Given / When / Then) | Story Points | Sprint |
| :---: | :--- | :--- | :---: | :---: |
| **`US-05`** | **As the** AI Pipeline Service, **I want** Stage 1 (`YOLOv8`) to detect flame and smoke bounding boxes from uploaded clips or CCTV frames and generate an annotated verification image, **so that** dispatchers have visual proof of the fire. | **Given** an input video clip or frame, **When** Stage 1 runs, **Then** it outputs `yolov8_confidence`, `flame_roi_ratio`, `smoke_roi_ratio`, and saves an annotated bounding-box snapshot. | `8` | **Sprint 2** |
| **`US-06`** | **As the** AI Pipeline Service, **I want** Stage 1 to filter out urban false positives (headlights, streetlights, neon signs, sunset glare), **so that** BFP stations are not flooded with false alarms. | **Given** non-fire bright urban imagery, **When** evaluated across consecutive frames, **Then** the pipeline rejects transient glare and does not trigger an active BFP alarm. | `5` | **Sprint 2** |
| **`US-07`** | **As the** AI Pipeline Service, **I want** Stage 2 (`MobileNetV3-GRU`) to analyze temporal flame expansion and smoke dynamics to estimate Heat Release Rate (HRR) and classify the **Visual Calorimetry Severity Tier** (`LOW`, `MODERATE`, `HIGH`), **so that** fire intensity is quantified from standard RGB video. | **Given** cropped ROI sequences from Stage 1, **When** Stage 2 runs, **Then** it computes `temporal_growth_rate`, `estimated_hrr_kw`, and classifies `calorimetry_tier` into `LOW`, `MODERATE`, or `HIGH`. | `8` | **Sprint 2** |
| **`US-08`** | **As a** BFP Dispatcher, **I want** the system to combine the **Visual Calorimetry Severity Tier** with the **Weather Fire Behavior Modifier** to automatically output **1st Alarm**, **2nd Alarm**, or **3rd Alarm**, **so that** I know how many fire trucks to deploy immediately. | **Given** `calorimetry_tier` and `weather_risk_level`, **When** the BFP Alarm Classifier runs, **Then** it outputs both the Calorimetry Tier (`LOW`/`MODERATE`/`HIGH`) and the official BFP Alarm (`FIRST_ALARM`, `SECOND_ALARM`, `THIRD_ALARM`) plus recommended truck count. | `5` | **Sprint 2** |

### Epic 3: Whole-Philippines GIS Command Map & BFP Dispatch Console (`EPIC-GIS-UI`)
| Story ID | User Story (As a... I want to... So that...) | Acceptance Criteria (Given / When / Then) | Story Points | Sprint |
| :---: | :--- | :--- | :---: | :---: |
| **`US-09`** | **As a** BFP / LGU Operator, **I want** an interactive **Whole-Philippines GIS Map** showing all registered BFP stations, LGU CCTV nodes, and active fire incidents with instant zoom to my LGU/BFP jurisdiction, **so that** I have nationwide and local situational awareness. | **Given** the BFP Command Dashboard, **When** the map loads, **Then** the entire Philippines map is rendered with interactive markers for BFP stations, CCTV nodes, and color-coded 1st/2nd/3rd Alarm fire pins, plus a "Focus My LGU / BFP Station" selector. | `8` | **Sprint 3** |
| **`US-10`** | **As a** BFP Dispatcher, **I want** the GIS map to display a live **Weather & Fire Behavior HUD** (Wind Speed, Wind Direction, Temperature, Humidity, Rainfall) and draw a **Downwind Fire Spread Vector/Cone** on the map, **so that** I can predict which adjacent structures or barangays are at risk. | **Given** an active fire incident or clicked LGU on the map, **When** selected, **Then** the dashboard renders the live weather metrics card and draws a directional wind-spread cone pointing toward `spread_bearing_deg`. | `5` | **Sprint 3** |
| **`US-11`** | **As a** BFP Dispatcher, **I want** a Visual Calorimetry Verification Card showing the YOLOv8 annotated snapshot, estimated HRR ($\text{kW/MW}$), Calorimetry Tier badge, and **1st / 2nd / 3rd Alarm** badge, **so that** I can visually verify the AI assessment in seconds. | **Given** an incident in the alert queue, **When** clicked, **Then** the detail panel displays the annotated image/video, HRR metrics, Calorimetry Tier, and BFP Alarm level side by side. | `5` | **Sprint 3** |
| **`US-12`** | **As a** BFP Dispatcher, **I want** to confirm, dispatch trucks, escalate/de-escalate between **1st Alarm, 2nd Alarm, and 3rd Alarm**, and update incident status (`VERIFIED`, `DISPATCHED`, `UNDER_CONTROL`, `FIRE_OUT`, `FALSE_ALARM`), **so that** the entire emergency response is tracked. | **Given** an active incident, **When** the dispatcher clicks a status or alarm escalation button, **Then** `PATCH /api/v1/incidents/{id}/dispatch/` updates the incident and appends an audit entry to `dispatch_logs`. | `5` | **Sprint 3** |

### Epic 4: Citizen Web Reporter, LGU CCTV Simulator & System QA (`EPIC-WEB-QA`)
| Story ID | User Story (As a... I want to... So that...) | Acceptance Criteria (Given / When / Then) | Story Points | Sprint |
| :---: | :--- | :--- | :---: | :---: |
| **`US-13`** | **As a** Citizen, **I want** a mobile-responsive web reporting page where I can record or upload a fire video and automatically attach my GPS location (or pick a pin on the Philippines map), **so that** I can report a fire without installing an Android app or calling a hotline. | **Given** the Web Reporter page on a phone or desktop browser, **When** the user selects/records a video clip and clicks "Send Emergency Report", **Then** the clip and GPS coordinates are uploaded to `/api/v1/incidents/` and the user receives instant confirmation with the nearest BFP station name. | `5` | **Sprint 4** |
| **`US-14`** | **As an** LGU DRRMO Operator, **I want** a CCTV Feed Ingestion Simulator on the web platform that streams or triggers sample municipal CCTV fire clips through the AI pipeline, **so that** automated 24/7 CCTV detection can be demonstrated and tested live. | **Given** a registered LGU CCTV node, **When** a test fire stream/clip is fed into the CCTV monitor, **Then** the system automatically creates a `CCTV_AUTO` incident at the camera's coordinates with AI Calorimetry and BFP Alarm classification. | `5` | **Sprint 4** |
| **`US-15`** | **As the** QA & Research Team, **I want** automated unit/integration tests and latency/accuracy benchmarks for the two-stage AI pipeline, weather engine, and BFP alarm classifier, **so that** our thesis defense has empirical software engineering metrics. | **Given** the test suite (`python manage.py test` and AI benchmark script), **When** executed, **Then** all API, RLS, Weather, and Alarm mapping tests pass with end-to-end alert latency $\le 5.0\text{ seconds}$. | `5` | **Sprint 4** |

---

## 4. Detailed 8-Week Sprint Schedule

### Sprint 1 (Weeks 1–2): SE2 Foundation, Backend ERD & Philippines Weather Engine
- **Sprint Goal**: Establish formal SE2 governance in Git, merge and upgrade the Django 5 + PostgreSQL 16 scaffold to the full ERD, and implement real-time Philippine Weather & Fire Behavior lookup.
- **Deliverables**:
  1. Complete `/docs` (`SRS`, `SDD`, `Agile Plan`, `QA Workflow`) and `.github/` templates committed to repository.
  2. Merge and refactor `origin/copilot/scaffold-for-basic-transactions` (remove unused `mobile/Incident.kt` to maintain strict web focus).
  3. Implement models & migrations for `BFPStation`, `CCTVCamera`, `Incident`, `IncidentWeatherSnapshot`, `AIInferenceLog`, and `DispatchLog`.
  4. Implement `weather_service.py` (Open-Meteo live Philippines weather integration + downwind fire spread bearing calculator).
  5. Seed initial Philippine BFP Stations (e.g., BFP Lipa City, Batangas City, Tanauan, Metro Manila, Cebu, Davao) and LGU CCTV nodes.

### Sprint 2 (Weeks 3–4): Two-Stage AI Visual Calorimetry & BFP 1st/2nd/3rd Alarm Engine
- **Sprint Goal**: Integrate Stage 1 (`YOLOv8`) and Stage 2 (`MobileNetV3-GRU`) visual calorimetry with the Weather Fire Behavior Modifier to output **Calorimetry Tier** (`LOW`, `MODERATE`, `HIGH`) and **BFP Alarm Level** (`1st Alarm`, `2nd Alarm`, `3rd Alarm`).
- **Deliverables**:
  1. Stage 1 (`YOLOv8`) spatial fire/smoke ROI localization module + annotated bounding-box image generator.
  2. Stage 2 (`MobileNetV3-GRU`) temporal visual calorimetry scorer (flame area growth, smoke dynamics, estimated HRR in $\text{kW}$).
  3. BFP Alarm Decision Engine combining `calorimetry_tier` + `weather_risk_level` $\rightarrow$ `FIRST_ALARM`, `SECOND_ALARM`, `THIRD_ALARM`.
  4. End-to-end API integration on `POST /api/v1/incidents/` with unit tests covering all alarm escalation paths.

### Sprint 3 (Weeks 5–6): BFP Whole-Philippines GIS Command Dashboard
- **Sprint Goal**: Build the tactical React BFP & LGU Command Dashboard with the Whole-Philippines interactive map, live weather/wind-spread overlays, and 1st/2nd/3rd Alarm dispatch console.
- **Deliverables**:
  1. Interactive **Whole-Philippines GIS Map** (Leaflet / MapLibre) showing nationwide and local LGU/BFP stations, CCTV camera nodes, and pulsing fire incident pins.
  2. **LGU / BFP Jurisdiction Switcher** (quickly zoom from full Philippines view to Lipa City / Batangas or any selected LGU/BFP station).
  3. **Live Weather & Fire Behavior Overlay** (Temperature, Humidity, Wind Speed/Direction, Rainfall HUD + directional Downwind Fire Spread Cone drawn on the map).
  4. **Visual Calorimetry & Dispatch Panel** displaying YOLOv8 annotated media, HRR tier badge, **1st / 2nd / 3rd Alarm** badge, recommended fire trucks, and status/escalation controls.

### Sprint 4 (Weeks 7–8): Citizen Web Reporter, CCTV Stream Simulator, QA & Final Defense
- **Sprint Goal**: Complete the mobile-responsive Web Citizen Reporter and LGU CCTV Feed Simulator, run end-to-end QA and BFP User Acceptance Testing (UAT), and prepare the final Software Engineering 2 deployment.
- **Deliverables**:
  1. **Mobile-Responsive Citizen Web Reporter** (HTML5 camera/video upload + automatic browser GPS or map-pin fallback).
  2. **LGU CCTV Stream Simulator** allowing panelists/operators to trigger live CCTV video feeds and watch automatic detection, weather lookup, and BFP alarm dispatch on the Philippines map.
  3. Full test execution report (Unit tests, PostgreSQL RLS security tests, AI latency & accuracy metrics, BFP UAT sign-off).

---

## 5. Definition of Ready (DoR) & Definition of Done (DoD)

### Definition of Ready (Before a User Story Enters a Sprint)
- [ ] User story is clearly written in *As a / I want / So that* format.
- [ ] Acceptance criteria are defined in testable *Given / When / Then* format.
- [ ] Story points are estimated and a primary owner from the 4-person team is assigned.
- [ ] Required API contracts or UI wireframes (Figma) are agreed upon.

### Definition of Done (Before a User Story is Marked Complete)
- [ ] Code is implemented on a dedicated feature branch (`feature/SIK-XX-description`).
- [ ] Automated unit/API tests pass (`python manage.py test` and frontend build check).
- [ ] No unhandled console errors, broken links, or exposed secrets.
- [ ] Pull Request is reviewed and approved by at least **1 other team member** using the PR checklist.
- [ ] Feature is demonstrated working in the local/Docker environment against the Acceptance Criteria.

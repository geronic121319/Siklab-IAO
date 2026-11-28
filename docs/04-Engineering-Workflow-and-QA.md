# Engineering Workflow, Git Standards & Quality Assurance (QA) Plan
## SIKLAB.AIO — Software Engineering 2 Playbook

---

## 1. Git Branching Strategy (GitHub Flow / Agile Feature Branching)

To prevent broken builds and merge conflicts among our 4-person team (**Fegalan, Geron, Sebolino, Zapico**), we enforce a strict 3-tier branching model:

```mermaid
gitGraph
    commit id: "Initial Main (Landing Page + SE2 Docs)"
    branch develop
    checkout develop
    commit id: "Sprint 1: Merge & Upgrade Django/React Scaffold"
    branch feature/SIK-01-postgres-erd
    checkout feature/SIK-01-postgres-erd
    commit id: "feat(db): add BFPStation, CCTVCamera, Weather models"
    checkout develop
    merge feature/SIK-01-postgres-erd
    branch feature/SIK-03-ph-weather-api
    checkout feature/SIK-03-ph-weather-api
    commit id: "feat(weather): add Open-Meteo PH fire spread engine"
    checkout develop
    merge feature/SIK-03-ph-weather-api
    checkout main
    merge develop tag: "v0.1.0-sprint1"
```

### Branch Naming Rules
- **`main`**: Production-ready, stable branch. Only updated via Pull Request from `develop` at the end of each Sprint Review.
- **`develop`**: Active integration branch for the current Sprint. All feature branches branch off from `develop` and merge back into `develop`.
- **`feature/US-XX-short-description`**: For new User Stories (e.g., `feature/US-03-ph-weather-engine`, `feature/US-09-philippines-gis-map`).
- **`fix/US-XX-short-description`**: For bug fixes discovered during testing (e.g., `fix/US-08-second-alarm-wind-threshold`).
- **`docs/short-description`**: For documentation updates (e.g., `docs/update-api-spec`).

---

## 2. Commit Message Convention (Conventional Commits)

Every commit message MUST follow the **Conventional Commits** specification so our Git history reads like a professional engineering log:

```text
<type>(<scope>): <short imperative summary> [US-XX]
```

### Allowed Types & Scopes
- **Types**:
  - `feat`: A new feature or user story implementation
  - `fix`: A bug fix
  - `refactor`: Code improvement that neither fixes a bug nor adds a feature
  - `test`: Adding or updating unit/integration tests
  - `docs`: Documentation changes (`README.md`, `docs/`)
  - `chore`: Build scripts, Docker configs, dependency updates
- **Scopes**: `backend`, `ai`, `weather`, `gis-map`, `dashboard`, `web-reporter`, `db`, `docs`
- **Examples**:
  - `feat(weather): integrate real-time PH weather & downwind fire spread vector [US-03]`
  - `feat(ai): map YOLOv8 + MobileNetV3-GRU tier to BFP 1st/2nd/3rd Alarm [US-08]`
  - `feat(gis-map): render Whole-Philippines BFP station & CCTV layers [US-09]`
  - `test(backend): verify PostgreSQL RLS policies for dispatcher vs reporter [US-01]`

---

## 3. Pull Request (PR) & Code Review Procedure

1. **Never push directly to `main`**.
2. Before opening a PR into `develop`:
   - Rebase or merge the latest `develop` into your feature branch:
     ```bash
     git fetch origin
     git rebase origin/develop
     ```
   - Run the backend test suite locally:
     ```bash
     DB_ENGINE=django.db.backends.sqlite3 POSTGRES_DB=/tmp/siklab.sqlite3 python manage.py test
     ```
   - Verify the React frontend builds cleanly:
     ```bash
     cd frontend && npm run build
     ```
3. Fill out the GitHub Pull Request template (`.github/pull_request_template.md`), linking the User Story ID (`US-XX`) and attaching a screenshot or terminal test output.
4. At least **one teammate** must review the diff, verify the Acceptance Criteria, and approve before merging.

---

## 4. Software Quality Assurance (QA) & Testing Plan

We apply a 4-layer testing pyramid to verify both software reliability and AI calorimetry accuracy:

### Layer 1: Unit & Database Security Testing (Django / PostgreSQL)
- **Model & Schema Tests**: Verify creation and constraints of `BFPStation`, `CCTVCamera`, `Incident`, `IncidentWeatherSnapshot`, `AIInferenceLog`, and `DispatchLog`.
- **Haversine Routing Tests**: Verify that an incident in Lipa City (`13.9411, 121.1631`) resolves to *BFP Lipa City Central Fire Station* rather than a station in Manila or Cebu.
- **BFP Alarm Escalation Matrix Tests**:
  - Verify `LOW` Calorimetry Tier + `NORMAL` Weather $\rightarrow$ `FIRST_ALARM` (1st Alarm).
  - Verify `LOW` Calorimetry Tier + `SEVERE` Wind/Humidity $\rightarrow$ `SECOND_ALARM` (2nd Alarm).
  - Verify `MODERATE` Calorimetry Tier + `NORMAL` Weather $\rightarrow$ `SECOND_ALARM` (2nd Alarm).
  - Verify `MODERATE` Calorimetry Tier + `SEVERE` Wind $\rightarrow$ `THIRD_ALARM` (3rd Alarm).
  - Verify `HIGH` Calorimetry Tier + Any Weather $\rightarrow$ `THIRD_ALARM` (3rd Alarm).
- **Row-Level Security (RLS) Tests**: Verify `DatabaseRoleMiddleware` restricts `reporter` sessions from modifying `dispatcher` alarm levels.

### Layer 2: REST API & Weather Integration Testing
- Test `POST /api/v1/incidents/` with multipart video/image payload and GPS coordinates.
- Test `GET /api/v1/weather/live/?lat=13.9411&lng=121.1631` and verify graceful fallback when offline (`NFR-AVAIL-01`).
- Test `PATCH /api/v1/incidents/{id}/dispatch/` to verify alarm escalation (`1st Alarm` $\rightarrow$ `2nd Alarm` $\rightarrow$ `3rd Alarm`) creates an immutable `DispatchLog` record.

### Layer 3: Two-Stage AI Visual Calorimetry Evaluation Metrics
For our thesis evaluation chapter and Sprint 2/4 validation, the AI pipeline is benchmarked on:
1. **Stage 1 (`YOLOv8` Spatial Detection)**:
   - Precision, Recall, F1-Score, and **mAP@50** on fire and smoke bounding boxes.
   - **False Positive Rate (FPR)** on urban challenge clips (headlights, streetlights, sunset glare).
2. **Stage 2 (`MobileNetV3-GRU` Temporal Visual Calorimetry)**:
   - Classification Accuracy and **Macro F1-Score** across the 3 Visual Calorimetry Severity Tiers (`LOW`, `MODERATE`, `HIGH`).
   - **End-to-End Inference Latency (ms)** per clip/frame sequence (Target: $\le 5000\text{ ms}$ total pipeline latency).

### Layer 4: User Acceptance Testing (UAT) Criteria for BFP & LGU Scenarios

| Scenario ID | UAT Scenario Description | Expected System Outcome | Pass / Fail Criteria |
| :---: | :--- | :--- | :--- |
| **`UAT-01`** | **Citizen Web Fire Report in Lipa City** | Citizen uploads a developing fire video with GPS; system classifies `MODERATE` Calorimetry Tier, fetches live Lipa weather, declares **2nd Alarm**, and alerts BFP Lipa Station on the Philippines map. | Alert appears on map in $\le 5\text{s}$ with annotated ROI, weather card, and **2nd Alarm** badge. |
| **`UAT-02`** | **Automated LGU CCTV Early Ignition Detection** | LGU CCTV feed detects a small incipient fire under calm weather; system classifies `LOW` Calorimetry Tier and declares **1st Alarm**. | `CCTV_AUTO` pin appears at exact camera coordinates with **1st Alarm** (1–2 trucks recommended). |
| **`UAT-03`** | **Wind-Driven Fire Escalation on Philippines GIS Map** | Incident with `MODERATE` fire occurs under $>30\text{ km/h}$ wind and low humidity; system escalates recommendation to **3rd Alarm** and renders the downwind spread cone on the map. | Map renders directional wind cone and displays **3rd Alarm** weather-amplified warning. |
| **`UAT-04`** | **Whole-Philippines to Local LGU Drill-Down** | Dispatcher views nationwide Philippines map, switches selector to an LGU/BFP station, inspects live local weather, and logs truck dispatch. | Map smoothly zooms to LGU jurisdiction, displays local weather HUD, and records `DISPATCHED` audit log. |

# System Design Document (SDD) — Architecture, ERD & API Specification
## SIKLAB.AIO — BFP Fire Severity Calorimetry & Philippines GIS Command Platform

---

## 1. High-Level System Architecture

**SIKLAB.AIO** follows a modular 4-tier web architecture containerized via Docker Compose:
1. **Presentation & Ingestion Tier (Web Clients & CCTV Streams)**:
   - **BFP & LGU GIS Command Dashboard (React 18 + Vite + Leaflet/MapLibre)**: Displays the interactive Whole-Philippines map, LGU/BFP station pins, live weather & wind spread cones, AI visual calorimetry telemetry, and 1st/2nd/3rd Alarm dispatch controls.
   - **Citizen Mobile-Responsive Web Reporter (React / HTML5 Media & Geolocation)**: Enables zero-install browser video capture and GPS reporting.
   - **LGU CCTV Stream Simulator / RTSP Worker**: Feeds live or pre-recorded municipal CCTV streams into the detection pipeline.
2. **Application & API Gateway Tier (Django 5 REST & Realtime API)**:
   - Handles authentication, Role-Based Access Control (RBAC), PostgreSQL Row-Level Security (RLS) session injection, Haversine nearest-BFP-station routing, and incident lifecycle management.
3. **AI Visual Calorimetry & Weather Fire Behavior Tier (Python Service)**:
   - **Stage 1 (`YOLOv8`)**: Spatial fire and smoke ROI bounding-box detector.
   - **Stage 2 (`MobileNetV3-GRU`)**: Temporal feature extractor & sequence model estimating Heat Release Rate (HRR) and **Visual Calorimetry Severity Tier** (`LOW`, `MODERATE`, `HIGH`).
   - **Weather & Fire Behavior Engine**: Queries real-time weather at incident coordinates (`Open-Meteo API` for the Philippines), calculates downwind spread direction and weather risk multiplier, and determines the official **BFP Alarm Level** (`FIRST_ALARM`, `SECOND_ALARM`, `THIRD_ALARM`).
4. **Data & Media Persistence Tier (PostgreSQL 16 + Media Volume)**:
   - Normalized relational schema with PostgreSQL RLS policies and local/object storage for raw video clips and YOLOv8-annotated verification snapshots.

```mermaid
flowchart TB
    subgraph Clients["1. Web & CCTV Ingestion Layer"]
        WEB_REP["Citizen Web Reporter<br/>(HTML5 Camera + GPS)"]
        CCTV_FEED["LGU CCTV Streamer<br/>(Barangay / Municipal Feeds)"]
        BFP_DASH["BFP & LGU Command Dashboard<br/>(React + Whole-Philippines GIS Map)"]
    end

    subgraph Core["2. Django 5 Application & AI Core"]
        API["Django 5 REST API<br/>(RBAC + Postgres RLS Middleware)"]
        WX_SVC["Weather & Fire Behavior Engine<br/>(Open-Meteo PH Telemetry)"]
        subgraph AI_PIPE["Two-Stage Visual Calorimetry Pipeline"]
            STAGE1["Stage 1: YOLOv8<br/>Flame & Smoke ROI Localization"]
            STAGE2["Stage 2: MobileNetV3-GRU<br/>Temporal Calorimetry & HRR Scaling"]
        end
        ALARM_ENG["BFP Alarm Classifier<br/>(Calorimetry Tier + Weather -> 1st/2nd/3rd Alarm)"]
    end

    subgraph Data["3. Persistence Layer"]
        PG[("PostgreSQL 16<br/>RLS-Protected Relational DB")]
        MEDIA[("Media Store<br/>Raw Clips & Annotated ROIs")]
    end

    WEB_REP -- "POST /api/v1/incidents/report (Video + Lat/Lng)" --> API
    CCTV_FEED -- "Frame / Clip Stream" --> API
    API --> STAGE1
    STAGE1 -- "Cropped ROI Sequence" --> STAGE2
    API --> WX_SVC
    STAGE2 -- "Calorimetry Tier + Est. HRR" --> ALARM_ENG
    WX_SVC -- "Wind, Temp, Humidity, Spread Vector" --> ALARM_ENG
    ALARM_ENG -- "Tier + 1st/2nd/3rd Alarm" --> API
    API --> PG
    API --> MEDIA
    API -- "Live Incidents, GIS Pins & Weather HUD" --> BFP_DASH
```

---

## 2. Two-Stage AI + Weather $\rightarrow$ BFP Alarm Decision Logic

### 2.1 Visual Calorimetry Severity Tiers (AI Output)
The `YOLOv8` + `MobileNetV3-GRU` pipeline analyzes $N$ consecutive frames from a citizen report or LGU CCTV feed and outputs:
- `yolov8_confidence`: Mean bounding-box detection confidence ($0.0\text{--}1.0$).
- `flame_roi_ratio`: Ratio of active flame bounding-box area to total frame area ($0.0\text{--}1.0$).
- `smoke_roi_ratio`: Ratio of smoke plume area to total frame area ($0.0\text{--}1.0$).
- `temporal_growth_rate`: Frame-to-frame expansion velocity of the flame/smoke ROI ($\Delta \text{Area} / \Delta t$).
- `estimated_hrr_kw`: Estimated Heat Release Rate ($\text{kW}$) derived from visual calorimetry features.
- `calorimetry_tier`:
  - **`LOW`**: $\text{HRR} < 500\text{ kW}$ and `flame_roi_ratio` $< 0.10$
  - **`MODERATE`**: $500\text{ kW} \le \text{HRR} \le 2000\text{ kW}$ or $0.10 \le \text{flame\_roi\_ratio} \le 0.30$
  - **`HIGH`**: $\text{HRR} > 2000\text{ kW}$ or `flame_roi_ratio` $> 0.30$

### 2.2 Weather Fire Behavior Modifier & BFP Alarm Mapping
At the incident's coordinates $(\text{lat}, \text{lng})$, the Weather Service retrieves current Philippine meteorological conditions and computes:
- **Downwind Spread Bearing**:
  $$\theta_{\text{spread}} = (\theta_{\text{wind\_from}} + 180^\circ) \bmod 360^\circ$$
- **Weather Fire Risk Index (`weather_risk_level`)**:
  - `SEVERE`: Wind Speed $\ge 30\text{ km/h}$ OR (Wind Speed $\ge 20\text{ km/h}$ AND Relative Humidity $< 45\%$ AND Precipitation $< 0.5\text{ mm}$)
  - `ELEVATED`: Wind Speed $15\text{--}29\text{ km/h}$ OR Relative Humidity $45\%\text{--}55\%$ OR Temperature $\ge 33^\circ\text{C}$
  - `NORMAL`: Wind Speed $< 15\text{ km/h}$ AND Relative Humidity $> 55\%$ (or active rainfall $\ge 2.0\text{ mm/h}$)

| Visual Calorimetry Tier (`calorimetry_tier`) | Weather Fire Risk (`weather_risk_level`) | Resulting BFP Alarm (`bfp_alarm_level`) | BFP Operational Response Guideline |
| :--- | :--- | :--- | :--- |
| **`LOW`** | `NORMAL` or `ELEVATED` | **`FIRST_ALARM` (1st Alarm)** | Dispatch 1–2 Fire Trucks from nearest BFP station; monitor CCTV/weather. |
| **`LOW`** | `SEVERE` *(High wind / dry air escalation)* | **`SECOND_ALARM` (2nd Alarm)** | Escalated due to rapid wind-driven spread risk; dispatch 3–4 Fire Trucks. |
| **`MODERATE`** | `NORMAL` or `ELEVATED` | **`SECOND_ALARM` (2nd Alarm)** | Dispatch 3–4 Fire Trucks + EMS/Rescue from Municipal/City BFP. |
| **`MODERATE`** | `SEVERE` *(Severe wind spread vector)* | **`THIRD_ALARM` (3rd Alarm)** | Escalated due to dangerous downwind exposure; dispatch 5+ Fire Trucks. |
| **`HIGH`** | Any (`NORMAL`, `ELEVATED`, `SEVERE`) | **`THIRD_ALARM` (3rd Alarm)** | Critical structural blaze; dispatch 5+ Fire Trucks + District BFP reinforcement. |

---

## 3. Database Design & Entity-Relationship Diagram (ERD)

This normalized PostgreSQL 16 schema expands the initial `Incident` prototype table in `origin/copilot/scaffold-for-basic-transactions` to support BFP stations, LGU CCTV cameras, AI calorimetry telemetry, live weather snapshots, and BFP dispatch logs.

```mermaid
erDiagram
    BFP_STATION ||--o{ USER : "assigns_personnel"
    BFP_STATION ||--o{ INCIDENT : "nearest_jurisdiction"
    CCTV_CAMERA ||--o{ INCIDENT : "triggers_auto_detection"
    INCIDENT ||--|| INCIDENT_WEATHER_SNAPSHOT : "captures_environment"
    INCIDENT ||--o{ AI_INFERENCE_LOG : "produces_calorimetry"
    INCIDENT ||--o{ DISPATCH_LOG : "records_bfp_actions"
    USER ||--o{ DISPATCH_LOG : "executes_dispatch"

    BFP_STATION {
        bigint id PK
        varchar name "e.g., BFP Lipa City Central Fire Station"
        varchar region "e.g., Region IV-A (CALABARZON)"
        varchar province "e.g., Batangas"
        varchar municipality "e.g., Lipa City"
        double latitude
        double longitude
        varchar contact_hotline
        int available_trucks
        boolean is_active
    }

    USER {
        bigint id PK
        varchar username
        varchar role "reporter | dispatcher | lgu_admin"
        bigint bfp_station_id FK
    }

    CCTV_CAMERA {
        bigint id PK
        varchar camera_code UK "e.g., LIPA-BRGY1-CAM01"
        varchar name
        varchar municipality
        varchar barangay
        double latitude
        double longitude
        varchar stream_url
        varchar status "ONLINE | OFFLINE | MAINTENANCE"
        datetime created_at
    }

    INCIDENT {
        bigint id PK
        varchar source_type "WEB_REPORT | CCTV_AUTO"
        varchar description
        double latitude
        double longitude
        varchar municipality
        varchar barangay
        varchar calorimetry_tier "LOW | MODERATE | HIGH | UNKNOWN"
        varchar bfp_alarm_level "FIRST_ALARM | SECOND_ALARM | THIRD_ALARM"
        varchar status "PENDING | VERIFIED | DISPATCHED | UNDER_CONTROL | FIRE_OUT | FALSE_ALARM"
        varchar reporter_id
        bigint cctv_camera_id FK
        bigint nearest_station_id FK
        double distance_to_station_km
        datetime created_at
        datetime updated_at
    }

    INCIDENT_WEATHER_SNAPSHOT {
        bigint id PK
        bigint incident_id FK
        double temperature_c
        double humidity_pct
        double wind_speed_kmh
        double wind_direction_deg
        varchar wind_compass "e.g., NE, SW"
        double precipitation_mm
        double spread_bearing_deg
        varchar weather_risk_level "NORMAL | ELEVATED | SEVERE"
        datetime fetched_at
    }

    AI_INFERENCE_LOG {
        bigint id PK
        bigint incident_id FK
        double yolov8_confidence
        double flame_roi_ratio
        double smoke_roi_ratio
        double temporal_growth_rate
        double estimated_hrr_kw
        varchar calorimetry_tier "LOW | MODERATE | HIGH"
        varchar raw_media_url
        varchar annotated_media_url
        int inference_latency_ms
        datetime created_at
    }

    DISPATCH_LOG {
        bigint id PK
        bigint incident_id FK
        bigint dispatcher_id FK
        varchar action_type "VERIFY | DISPATCH | ESCALATE_ALARM | STATUS_CHANGE"
        varchar previous_alarm_level
        varchar new_alarm_level "FIRST_ALARM | SECOND_ALARM | THIRD_ALARM"
        int trucks_dispatched
        text remarks
        datetime created_at
    }
```

---

## 4. REST API v1 & Realtime Payload Specification

### 4.1 Core Endpoints

| Method | Endpoint | Role Access | Description |
| :---: | :--- | :---: | :--- |
| `GET` | `/api/v1/map/overview/` | `dispatcher`, `lgu_admin`, Public Read | Returns all active BFP stations, LGU CCTV camera nodes, and active fire incidents across the Philippines for the GIS map. |
| `GET` | `/api/v1/weather/live/?lat={lat}&lng={lng}` | All | Fetches real-time weather and fire behavior spread telemetry for any clicked LGU/BFP station or coordinate on the Philippines map. |
| `GET` | `/api/v1/incidents/` | `dispatcher`, `lgu_admin` (`reporter` via RLS) | Lists incidents including `calorimetry_tier`, `bfp_alarm_level`, nearest BFP station, weather snapshot, and latest AI inference metrics. |
| `POST` | `/api/v1/incidents/` | `reporter`, `CCTV_AUTO` | Submits a new fire report (video/image + GPS coordinates), triggers Stage 1 & Stage 2 AI visual calorimetry + Weather lookup, and returns the classified tier and BFP Alarm level. |
| `PATCH` | `/api/v1/incidents/{id}/dispatch/` | `dispatcher` | Updates incident status (`VERIFIED`, `DISPATCHED`, `UNDER_CONTROL`, `FIRE_OUT`, `FALSE_ALARM`), escalates/de-escalates `bfp_alarm_level` (`FIRST_ALARM`, `SECOND_ALARM`, `THIRD_ALARM`), and writes an audit record to `dispatch_logs`. |
| `GET` | `/api/v1/stations/` | All | Lists registered BFP fire stations with coordinates, jurisdictions, and apparatus availability. |
| `GET/POST` | `/api/v1/cameras/` | `lgu_admin`, `dispatcher` | Lists or registers LGU CCTV camera nodes with fixed coordinates and stream URLs. |

### 4.2 Sample Incident & Calorimetry Response Payload (`GET /api/v1/incidents/{id}/`)

```json
{
  "id": 104,
  "source_type": "CCTV_AUTO",
  "description": "Automated CCTV fire detection near Public Market Block B",
  "latitude": 13.9411,
  "longitude": 121.1631,
  "municipality": "Lipa City",
  "barangay": "Barangay Poblacion",
  "calorimetry_tier": "MODERATE",
  "bfp_alarm_level": "SECOND_ALARM",
  "status": "VERIFIED",
  "nearest_station": {
    "id": 1,
    "name": "BFP Lipa City Central Fire Station",
    "distance_km": 1.42,
    "recommended_trucks": 3
  },
  "ai_calorimetry": {
    "yolov8_confidence": 0.91,
    "flame_roi_ratio": 0.19,
    "smoke_roi_ratio": 0.34,
    "temporal_growth_rate": 0.045,
    "estimated_hrr_kw": 1250.0,
    "annotated_media_url": "/media/incidents/104/annotated_roi.jpg",
    "inference_latency_ms": 380
  },
  "weather_fire_behavior": {
    "temperature_c": 32.4,
    "humidity_pct": 48.0,
    "wind_speed_kmh": 22.5,
    "wind_direction_deg": 45.0,
    "wind_compass": "NE",
    "precipitation_mm": 0.0,
    "spread_bearing_deg": 225.0,
    "spread_direction_label": "Southwest (SW)",
    "weather_risk_level": "ELEVATED"
  },
  "created_at": "2026-11-29T10:30:00+08:00"
}
```

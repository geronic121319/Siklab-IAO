# System Requirements Specification (SRS)
## SIKLAB.AIO — Real-Time Fire Severity Scaling, Philippines GIS & Weather-Aware BFP Dispatch System

- **Standard Compliance**: ISO/IEC/IEEE 29148:2018 (Systems and Software Engineering — Life Cycle Processes — Requirements Engineering)
- **Institution**: National University Lipa — BS Computer Science (*Software Engineering 2*)
- **Development Timeline**: 2 Months (8 Weeks / 4 Sprints)
- **Project Team**:
  - Fegalan, Jeff Sebastian C.
  - Geron, Irwin Huey C.
  - Sebolino, Alfonso Vianney
  - Zapico, John Abrahm

---

## 1. Introduction

### 1.1 Purpose
This System Requirements Specification (SRS) defines the functional and non-functional requirements for **SIKLAB.AIO**, an AI-integrated fire detection, visual calorimetry, environmental fire-behavior modeling, and emergency dispatch web platform built for the **Bureau of Fire Protection (BFP)**, **Local Government Units (LGUs) / DRRMOs**, and **Filipino Communities**.

### 1.2 Scope & Platform Boundaries
- **Web-First Architecture (No Native Android App in Current Release)**:
  - **BFP & LGU GIS Command Center (Desktop/Tablet Web App)**: Interactive **Whole-Philippines GIS Map** allowing dispatchers to view nationwide and local LGU/BFP station jurisdictions, live CCTV camera nodes, active fire incidents, real-time weather telemetry, downwind fire spread predictions, **Visual Calorimetry Severity Tiers**, and **BFP Alarm Classifications (1st Alarm, 2nd Alarm, 3rd Alarm)**.
  - **Citizen Mobile-Responsive Web Reporter**: Browser-based reporting interface enabling residents to record/upload live fire clips and automatically attach HTML5 GPS coordinates without downloading a native mobile app or dialing an emergency hotline.
  - **Automated LGU CCTV Ingestion Service**: Software pipeline that monitors municipal and barangay RGB CCTV video streams/feeds 24/7.
  - **Two-Stage AI & Weather Fire Behavior Engine**:
    1. **Stage 1 (`YOLOv8`)**: Spatial fire and smoke Region-of-Interest (ROI) localization and urban false-positive rejection.
    2. **Stage 2 (`MobileNetV3-GRU`)**: Temporal visual calorimetry estimating relative **Heat Release Rate (HRR)**, flame expansion velocity, and smoke plume turbulence.
    3. **Environmental Fire Behavior Combiner**: Integrates real-time weather telemetry (wind speed, wind direction, temperature, relative humidity, and precipitation) at the incident's coordinates to output both the **Visual Calorimetry Severity Tier** (`Low`, `Moderate`, `High`) and the recommended **BFP Alarm Level** (`1st Alarm`, `2nd Alarm`, `3rd Alarm`).

---

## 2. Stakeholders & User Classes (Actors)

| Actor / Role ID | Actor Name | Primary Responsibilities & System Interactions |
| :--- | :--- | :--- |
| **`ACT-01`** | **Citizen Web Reporter** | Uses a smartphone or desktop browser to capture/upload a short fire video clip with automated GPS coordinates to alert the nearest BFP station immediately. |
| **`ACT-02`** | **LGU / Barangay CCTV Node** | Automated video stream source located at fixed municipal/barangay coordinates providing continuous RGB frames for unattended early fire detection. |
| **`ACT-03`** | **BFP Dispatcher / Fire Station Operator** | Monitors the Whole-Philippines GIS Command Map, inspects AI-annotated visual calorimetry reports and live weather/wind vectors, confirms or adjusts the **1st / 2nd / 3rd Alarm** classification, and logs apparatus dispatch through the incident lifecycle. |
| **`ACT-04`** | **LGU / DRRMO Administrator** | Registers and manages LGU CCTV camera nodes, BFP station jurisdictions, and user roles across their municipality or province. |

---

## 3. Functional Requirements (FR)

### 3.1 Citizen Mobile-Responsive Web Reporting (`FR-REP`)
| ID | Requirement Title | Description | Priority |
| :--- | :--- | :--- | :---: |
| **`FR-REP-01`** | **Browser Video Capture & Upload** | The web portal SHALL allow a citizen to capture a live video clip ($3\text{--}15\text{ seconds}$) or upload an existing video/image directly from a mobile or desktop web browser (`HTML5 MediaDevices / File API`). | **Must Have** |
| **`FR-REP-02`** | **Automated HTML5 Geolocation Lock** | The web reporter SHALL automatically acquire the reporter's GPS latitude and longitude via the browser Geolocation API, with a fallback interactive Philippines map pin selector if GPS permission is denied. | **Must Have** |
| **`FR-REP-03`** | **Zero-Hotline Instant Submission** | The reporter SHALL be able to submit an emergency report without mandatory account registration; the system SHALL tag the submission with a session/reporter identifier and timestamp. | **Must Have** |
| **`FR-REP-04`** | **Automated Nearest BFP & LGU Resolution** | Upon submission, the system SHALL compute the geodesic (Haversine) distance from the incident coordinates to all registered BFP stations and route the alert to the nearest BFP station and LGU command center. | **Must Have** |

### 3.2 LGU CCTV Stream Ingestion (`FR-CCTV`)
| ID | Requirement Title | Description | Priority |
| :--- | :--- | :--- | :---: |
| **`FR-CCTV-01`** | **CCTV Camera Node Registry** | The system SHALL allow LGU administrators to register CCTV cameras with fixed latitude, longitude, barangay/landmark address, LGU jurisdiction, and video stream/source URL. | **Must Have** |
| **`FR-CCTV-02`** | **Automated Frame Sampling & Ingestion** | The backend ingestion worker SHALL sample frames/clips from active CCTV feeds (or simulated LGU CCTV video streams during demonstration) and pass them to the Stage 1 YOLOv8 detector. | **Must Have** |
| **`FR-CCTV-03`** | **CCTV Auto-Incident Trigger** | When Stage 1 and Stage 2 confirm sustained fire/smoke across consecutive frames above the confidence threshold, the system SHALL automatically create or update an active `CCTV_AUTO` incident at the camera's fixed coordinates. | **Must Have** |

### 3.3 Two-Stage AI Visual Calorimetry Pipeline (`FR-AI`)
| ID | Requirement Title | Description | Priority |
| :--- | :--- | :--- | :---: |
| **`FR-AI-01`** | **Stage 1: YOLOv8 Flame & Smoke ROI Detection** | The AI service SHALL process incoming video frames using `YOLOv8` to detect and extract bounding-box Regions of Interest (ROIs) for active flames and smoke plumes, recording detection confidence ($0.0\text{--}1.0$) and ROI area ratio. | **Must Have** |
| **`FR-AI-02`** | **Urban False-Positive Filtering** | The pipeline SHALL reject non-fire bright objects (vehicle headlights, streetlights, neon signage, sunset reflections) by requiring multi-frame spatial-temporal consistency before triggering an alarm. | **Must Have** |
| **`FR-AI-03`** | **Stage 2: MobileNetV3-GRU Temporal Calorimetry** | For confirmed ROIs, the system SHALL pass frame sequences through `MobileNetV3` (spatial features: flame area, color intensity, smoke opacity) and `GRU` (temporal dynamics: flame expansion velocity, flicker rate, plume turbulence) to estimate relative **Heat Release Rate (HRR)** in kilowatts/megawatts ($\text{kW / MW}$). | **Must Have** |
| **`FR-AI-04`** | **Visual Calorimetry Severity Tier Output** | The AI service SHALL classify every confirmed fire incident into one of three **Visual Calorimetry Severity Tiers**:<br/>• **`LOW` (Tier 1 — Incipient)**: Est. $\text{HRR} < 500\text{ kW}$, flame ROI $< 10\%$, slow growth.<br/>• **`MODERATE` (Tier 2 — Developing)**: Est. $\text{HRR } 0.5\text{--}2.0\text{ MW}$, flame ROI $10\%\text{--}30\%$, rapid growth & dark turbulent plume.<br/>• **`HIGH` (Tier 3 — Critical Structural)**: Est. $\text{HRR} > 2.0\text{ MW}$, flame ROI $> 30\%$, high-velocity flame expansion & dense black smoke. | **Must Have** |
| **`FR-AI-05`** | **Annotated Visual Evidence Generation** | The AI service SHALL save an annotated snapshot/clip showing the YOLOv8 bounding boxes, confidence score, and estimated HRR overlay for BFP dispatcher verification. | **Must Have** |

### 3.4 Weather Telemetry & Fire Behavior Modeling (`FR-WX`)
| ID | Requirement Title | Description | Priority |
| :--- | :--- | :--- | :---: |
| **`FR-WX-01`** | **Real-Time Location Weather Fetch** | Whenever an incident is created or an LGU/BFP station is inspected on the map, the backend SHALL fetch live meteorological data at the exact latitude/longitude (via Open-Meteo / Weather API):<br/>1. **Ambient Temperature ($^\circ\text{C}$)**<br/>2. **Relative Humidity ($\%$)**<br/>3. **Wind Speed ($\text{km/h}$)**<br/>4. **Wind Direction (Degrees $0^\circ\text{--}360^\circ$ & Compass Bearing)**<br/>5. **Precipitation / Rainfall ($\text{mm}$)** | **Must Have** |
| **`FR-WX-02`** | **Fire Behavior & Downwind Spread Calculation** | The system SHALL compute a **Fire Behavior Risk Multiplier** and a **Downwind Fire Spread Bearing** ($(\text{Wind Source Direction} + 180^\circ) \bmod 360^\circ$) indicating the direction and velocity toward which wind is pushing flames and embers. | **Must Have** |
| **`FR-WX-03`** | **Dual Output: Calorimetry Tier + BFP 1st/2nd/3rd Alarm** | The system SHALL combine the **Visual Calorimetry Severity Tier** with the **Weather Fire Behavior Risk Multiplier** to output the official **BFP Alarm Level**:<br/>• **`1st Alarm` (`FIRST_ALARM`)**: `LOW` Calorimetry Tier under normal wind ($<15\text{ km/h}$) and normal humidity ($>50\%$).<br/>• **`2nd Alarm` (`SECOND_ALARM`)**: `MODERATE` Calorimetry Tier, OR `LOW` Calorimetry Tier amplified by high wind ($\ge 20\text{ km/h}$) and low humidity ($<45\%$).<br/>• **`3rd Alarm` (`THIRD_ALARM`)**: `HIGH` Calorimetry Tier, OR `MODERATE` Calorimetry Tier amplified by severe wind ($\ge 30\text{ km/h}$) and extreme heat/dryness. | **Must Have** |

### 3.5 Whole-Philippines GIS Map & BFP Command Dashboard (`FR-GIS` & `FR-DISP`)
| ID | Requirement Title | Description | Priority |
| :--- | :--- | :--- | :---: |
| **`FR-GIS-01`** | **Interactive Whole-Philippines GIS Map** | The command dashboard SHALL render an interactive map of the **entire Philippines** (default view covering Luzon, Visayas, and Mindanao, with instant "Zoom to Active LGU / BFP Station" controls). | **Must Have** |
| **`FR-GIS-02`** | **Multi-Layer GIS Markers & Jurisdiction Overlays** | The map SHALL display distinct interactive markers for:<br/>1. **BFP Fire Stations** (with station name, LGU, hotline, and available trucks)<br/>2. **Registered LGU CCTV Cameras** (with live status indicator)<br/>3. **Active Fire Incidents** (color-coded by **1st Alarm [Amber]**, **2nd Alarm [Orange-Red]**, **3rd Alarm [Crimson Pulsing]**) | **Must Have** |
| **`FR-GIS-03`** | **Live Weather & Wind Spread Cone Overlay** | Clicking an incident or LGU/BFP station on the Philippines map SHALL display a **Weather & Fire Behavior HUD** (Temperature, Humidity, Wind Speed/Direction, Rainfall) and render a directional **Downwind Fire Spread Cone/Vector** on the map. | **Must Have** |
| **`FR-DISP-01`** | **Real-Time Incident Alert Feed** | The BFP dashboard SHALL receive new and updated fire incidents in real time (via WebSockets / live polling) and trigger an audible/visual alert banner displaying both the **Visual Calorimetry Tier** and **BFP Alarm Level (1st / 2nd / 3rd Alarm)**. | **Must Have** |
| **`FR-DISP-02`** | **Visual Verification & Apparatus Recommendation** | The dispatcher SHALL be able to view the annotated fire video/snapshot, inspect the AI calorimetry metrics (HRR, flame ROI $\%$, growth trend), and view the recommended fire truck/apparatus count for 1st, 2nd, or 3rd Alarm response. | **Must Have** |
| **`FR-DISP-03`** | **BFP Alarm Escalation & Lifecycle Management** | The dispatcher SHALL be able to confirm or manually escalate/de-escalate the BFP Alarm Level (`1st Alarm` $\leftrightarrow$ `2nd Alarm` $\leftrightarrow$ `3rd Alarm`) and update incident status (`PENDING` $\rightarrow$ `VERIFIED` $\rightarrow$ `DISPATCHED` $\rightarrow$ `UNDER_CONTROL` $\rightarrow$ `FIRE_OUT` or `FALSE_ALARM`) with an immutable audit log. | **Must Have** |

### 3.6 Authentication, Authorization & Row-Level Security (`FR-AUTH`)
| ID | Requirement Title | Description | Priority |
| :--- | :--- | :--- | :---: |
| **`FR-AUTH-01`** | **Role-Based Access Control (RBAC)** | The system SHALL enforce three distinct roles: `reporter` (citizen submissions), `dispatcher` (BFP fire station operators), and `lgu_admin` (LGU/DRRMO system administrators). | **Must Have** |
| **`FR-AUTH-02`** | **PostgreSQL Row-Level Security (RLS)** | The Django database middleware SHALL inject `app.current_role` and `app.current_user_id` into PostgreSQL sessions so database-level RLS policies prevent unauthorized modification of BFP dispatch records. | **Must Have** |

---

## 4. Use Case Diagram

```mermaid
flowchart LR
    subgraph Actors["System Actors"]
        CIT["Citizen Web Reporter"]
        CCTV["LGU CCTV Stream Node"]
        BFP["BFP Dispatcher"]
        ADMIN["LGU / DRRMO Admin"]
    end

    subgraph SIKLAB["SIKLAB.AIO System Boundary"]
        UC1(["UC-01: Submit Web Fire Video + GPS"])
        UC2(["UC-02: Ingest LGU CCTV Video Stream"])
        UC3(["UC-03: Run Two-Stage AI Calorimetry<br/>(YOLOv8 + MobileNetV3-GRU)"])
        UC4(["UC-04: Fetch Weather & Compute<br/>Fire Behavior / BFP 1st-3rd Alarm"])
        UC5(["UC-05: Monitor Whole-Philippines GIS Map<br/>& Wind Spread Vector"])
        UC6(["UC-06: Verify Visual Evidence &<br/>Dispatch / Escalate BFP Alarm"])
        UC7(["UC-07: Manage LGU CCTV Nodes &<br/>BFP Station Jurisdictions"])
    end

    CIT --> UC1
    CCTV --> UC2
    UC1 --> UC3
    UC2 --> UC3
    UC3 --> UC4
    UC4 --> UC5
    BFP --> UC5
    BFP --> UC6
    ADMIN --> UC7
```

---

## 5. Non-Functional Requirements (NFR)

1. **`NFR-PERF-01` (End-to-End Alert Latency)**: Total processing time from video clip/frame arrival to BFP dashboard alert (including Stage 1 YOLOv8, Stage 2 MobileNetV3-GRU, and Weather API lookup) SHALL be $\le 5.0\text{ seconds}$ under normal operating conditions.
2. **`NFR-ACC-01` (AI Detection & Calorimetry Reliability)**:
   - Stage 1 (`YOLOv8`) target mAP@50 $\ge 0.80$ on fire/smoke validation dataset.
   - Stage 2 (`MobileNetV3-GRU`) target Macro-F1 score $\ge 0.80$ across the 3 Visual Calorimetry Severity Tiers (`LOW`, `MODERATE`, `HIGH`).
3. **`NFR-AVAIL-01` (Graceful Weather Fallback)**: If the external weather provider is unreachable or times out ($>2.0\text{ seconds}$), the system SHALL immediately fall back to baseline BFP Alarm classification using Visual Calorimetry alone without blocking the emergency dispatch alert.
4. **`NFR-SEC-01` (Data Privacy & Auditability)**: All citizen reports and CCTV feeds SHALL comply with the **Philippine Data Privacy Act of 2012 (RA 10173)**. Every BFP alarm change and dispatch action SHALL be recorded in an append-only `dispatch_logs` table with user ID and UTC+8 Philippine Standard Time (PST) timestamp.
5. **`NFR-USAB-01` (Emergency UI Contrast & Responsiveness)**: The BFP Command Center SHALL use a high-contrast dark tactical theme (`#060606` surface, `#CC1116` crimson alerts) optimized for 24/7 command center monitors, while the Citizen Web Reporter SHALL be responsive on mobile viewports ($360\text{px}\text{--}430\text{px}$ width).

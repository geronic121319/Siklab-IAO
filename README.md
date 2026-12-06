<div align="center">
  <img src="[assets/logo-icon.svg](https://www.siklab-aio.org/assets/logo-icon.png)" alt="SIKLAB.AIO Logo" width="84" height="84" />

  # SIKLAB.AIO
  ### Real-Time Fire Severity Scaling via a Two-Stage YOLOv8 & MobileNetV3-GRU Visual Calorimetry System with Whole-Philippines GIS & Weather-Aware BFP Alarm Dispatch

  **Saving Lives and Protecting Property through AI-Integrated CCTV, Web Fire Reporting & Environmental Fire Intelligence for LGUs and the Bureau of Fire Protection (BFP)**

  [![Platform](https://img.shields.io/badge/Domain-siklab--aio.org-CC1116?style=flat-square)](https://siklab-aio.org)
  [![AI Architecture](https://img.shields.io/badge/AI-YOLOv8_%2B_MobileNetV3--GRU-141312?style=flat-square)](#two-stage-ai--weather-fire-behavior-architecture)
  [![SE2 Docs](https://img.shields.io/badge/SE2_Process-ISO%2FIEC%2FIEEE_29148_%2B_Agile_Scrum-CC1116?style=flat-square)](#software-engineering-2-documentation-suite)
  [![Institution](https://img.shields.io/badge/Institution-National_University_Lipa-141312?style=flat-square)](#research-team)
</div>

---

## Overview

**SIKLAB.AIO** is a web-first, AI-powered early fire detection, visual calorimetry, environmental fire-behavior analysis, and emergency dispatch system built to assist **Local Government Units (LGUs)**, **Disaster Risk Reduction and Management Offices (DRRMOs)**, and the **Bureau of Fire Protection (BFP)** across the Philippines.

During a fire outbreak, every second lost between ignition and dispatch exponentially increases structural damage and risk to human life. **SIKLAB.AIO** bridges municipal CCTV feeds, citizen mobile-web video reports, and live Philippine meteorological data into one unified command pipeline:
1. **Detects fire and smoke in real time** from existing LGU CCTV feeds and zero-install citizen mobile web video reports (no native Android app installation required).
2. **Quantifies the fire's Visual Calorimetry Severity Tier (`Low`, `Moderate`, `High`)** using `YOLOv8` spatial ROI localization and `MobileNetV3-GRU` temporal sequence analysis—estimating relative Heat Release Rate (HRR) from standard RGB video.
3. **Integrates Real-Time Philippine Weather & Fire Behavior Telemetry** (wind speed, wind direction, ambient temperature, relative humidity, and rainfall) to predict downwind fire spread and output the official **BFP Alarm Classification (`1st Alarm`, `2nd Alarm`, `3rd Alarm`)** on an interactive **Whole-Philippines GIS Command Map**.

---

## Software Engineering 2 Documentation Suite

This project follows formal **Software Engineering 2 (SE2)** standards (ISO/IEC/IEEE 29148 Requirements Engineering, C4/ERD System Design, and a 2-Month / 4-Sprint Agile Scrum lifecycle). All engineering artifacts are maintained in [`docs/`](docs/):

| Document | Standard / Methodology | Description |
| :--- | :--- | :--- |
| **[01 — System Requirements Specification (SRS)](docs/01-SRS-System-Requirements.md)** | ISO/IEC/IEEE 29148 | Stakeholder actors, Functional Requirements (`FR-REP`, `FR-CCTV`, `FR-AI`, `FR-WX`, `FR-GIS`, `FR-DISP`, `FR-AUTH`), Use Case diagram, and Non-Functional Requirements. |
| **[02 — System Design Document (SDD)](docs/02-SDD-Architecture-and-Design.md)** | C4 Architecture + ERD + OpenAPI | 4-tier web architecture, Visual Calorimetry + Weather $\rightarrow$ BFP 1st/2nd/3rd Alarm decision matrix, normalized PostgreSQL 16 ERD, and REST API v1 specifications. |
| **[03 — Agile Backlog & 8-Week Sprint Plan](docs/03-Agile-Backlog-and-Sprint-Plan.md)** | Agile Scrum (4 Sprints / 8 Weeks) | 4 flexible team role tracks, prioritized Epics & User Stories (`US-01` to `US-15`) with Story Points and *Given/When/Then* acceptance criteria, and Definition of Done (DoD). |
| **[04 — Engineering Workflow & QA Plan](docs/04-Engineering-Workflow-and-QA.md)** | GitHub Flow + 4-Layer Test Pyramid | Git branching rules (`main`, `develop`, `feature/US-XX-...`), Conventional Commits, PR review checklist, AI calorimetry metrics, and BFP User Acceptance Testing (UAT). |

---

## Two-Stage AI & Weather Fire Behavior Architecture

SIKLAB.AIO estimates fire severity, caloric intensity, and environmental spread risk using a hybrid computer vision and meteorological pipeline:

```mermaid
flowchart LR
    A["Input Video Streams<br/>(LGU CCTV Feeds & Citizen Web Clips)"] --> B["Stage 1: YOLOv8<br/>Spatial Flame & Smoke ROI"]
    B --> C["Stage 2: MobileNetV3-GRU<br/>Temporal Visual Calorimetry (HRR)"]
    W["Live PH Weather Telemetry<br/>(Wind, Temp, Humidity, Rain)"] --> D["Fire Behavior &<br/>BFP Alarm Classifier"]
    C --> D
    D --> E["Dual Severity Output:<br/>1. Calorimetry Tier (Low/Mod/High)<br/>2. BFP Alarm (1st / 2nd / 3rd Alarm)"]
    E --> F["Whole-Philippines GIS Map<br/>(LGU/BFP Pins + Wind Spread Cone)"]
```

### Dual Severity & BFP Alarm Output Matrix

| Visual Calorimetry Severity Tier (`YOLOv8` + `MobileNetV3-GRU`) | Weather & Fire Behavior Modifier | Official BFP Alarm Level | Recommended Initial BFP Dispatch |
| :--- | :--- | :--- | :--- |
| **Tier 1: `LOW` (Incipient)**<br/>Est. $\text{HRR} < 500\text{ kW}$, flame ROI $<10\%$, light smoke | Normal humidity ($>55\%$), low wind ($<15\text{ km/h}$) | **1st Alarm (`FIRST_ALARM`)** | 1–2 Fire Trucks from nearest BFP Substation |
| **Tier 2: `MODERATE` (Developing)**<br/>Est. $\text{HRR } 0.5\text{--}2.0\text{ MW}$, expanding flame ROI $10\%\text{--}30\%$, dark turbulent plume *(or Tier 1 under Severe Wind/Dry Air)* | Elevated/severe wind ($15\text{--}30\text{ km/h}$) or low humidity ($<50\%$) | **2nd Alarm (`SECOND_ALARM`)** | 3–4 Fire Trucks + EMS/Rescue from City/Municipal BFP |
| **Tier 3: `HIGH` (Critical Structural)**<br/>Est. $\text{HRR} > 2.0\text{ MW}$, engulfed ROI $>30\%$, dense black plume *(or Tier 2 with severe wind spread vector)* | Strong wind ($\ge 30\text{ km/h}$), high ambient temp ($\ge 33^\circ\text{C}$), dry conditions | **3rd Alarm (`THIRD_ALARM`)** | 5+ Fire Trucks + District/Provincial BFP Reinforcement |

---

## Repository Structure

```text
Siklab-IAO/
├── docs/                                    # Formal Software Engineering 2 (SE2) Documentation Suite
│   ├── 01-SRS-System-Requirements.md        # ISO/IEC/IEEE 29148 System Requirements Specification
│   ├── 02-SDD-Architecture-and-Design.md    # Architecture, Weather-Alarm Matrix, PostgreSQL ERD & API Spec
│   ├── 03-Agile-Backlog-and-Sprint-Plan.md  # 8-Week (4-Sprint) Agile Scrum Backlog & User Stories
│   └── 04-Engineering-Workflow-and-QA.md    # Git Branching, Conventional Commits & QA/UAT Test Plan
├── .github/                                 # Agile Governance Templates
│   ├── pull_request_template.md             # PR review & Definition of Done checklist
│   └── ISSUE_TEMPLATE/
│       ├── user_story.md                    # Agile User Story template
│       └── bug_report.md                    # Defect tracking template
├── index.html                               # Landing page & project overview frontend (Figma design)
├── assets/                                  # Brand SVG icons & hero imagery
└── README.md                                # Project overview & SE2 documentation index
```

---

## Running the Landing Page Locally

```bash
cd Siklab-IAO
python3 -m http.server 8000
```
Then open **[http://localhost:8000](http://localhost:8000)** in your browser.

---

## Research Team

**SIKLAB.AIO** is developed as an undergraduate Software Engineering / Computer Science thesis at **National University Lipa** (*BS Computer Science*):

- **Fegalan, Jeff Sebastian C.**
- **Geron, Irwin Huey C.**
- **Sebolino, Alfonso Vianney**
- **Zapico, John Abrahm**

---

<div align="center">
  <sub><strong>SIKLAB.AIO</strong> — National University Lipa · BS Computer Science · <a href="https://siklab-aio.org">siklab-aio.org</a></sub>
</div>

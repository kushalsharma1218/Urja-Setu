# Urja-Setu

**Intelligent Grid Assurance and Revenue Protection Platform for BESCOM**

> AI for Bharat Hackathon | PAN IIT Bangalore x Government of Karnataka | Theme 8

Urja-Setu is a full-stack smart meter intelligence platform built to help electricity utilities detect theft patterns, understand feeder and zone-level risk, forecast demand, and generate actionable inspection briefs for field teams.

It combines:

- a FastAPI backend for APIs, seeding, alert workflows, and PDF brief generation
- a React/Vite frontend for dashboarding, map-based risk exploration, anomalies, forecasts, zones, and meter drill-down
- a PostgreSQL data layer for operational storage
- an optional ML workspace for synthetic data generation and artifact training
- Docker Compose for one-command local setup

---

## Table of Contents

- [What This App Does](#what-this-app-does)
- [Problem Statement](#problem-statement)
- [Key Capabilities](#key-capabilities)
- [Screens and User Journey](#screens-and-user-journey)
- [High-Level Design HLD](#high-level-design-hld)
- [Architecture Diagram](#architecture-diagram)
- [Application Flow](#application-flow)
- [Low-Level Design LLD](#low-level-design-lld)
- [Data Model](#data-model)
- [API Surface](#api-surface)
- [Tech Stack](#tech-stack)
- [Dependencies and Libraries](#dependencies-and-libraries)
- [Data Source and Kaggle Note](#data-source-and-kaggle-note)
- [ML Pipeline and Runtime Behavior](#ml-pipeline-and-runtime-behavior)
- [Repository Structure](#repository-structure)
- [Docker Setup](#docker-setup)
- [Environment Variables](#environment-variables)
- [How to Run](#how-to-run)
- [Useful URLs](#useful-urls)
- [Current Scope and Limitations](#current-scope-and-limitations)
- [Documentation](#documentation)

---

## What This App Does

Urja-Setu is designed for smart-meter operations teams and utility analysts. It helps answer questions like:

- Which Bengaluru zones are currently risky?
- Which meters show theft or tampering-like behavior?
- How much revenue could be leaking due to abnormal consumption?
- What is the likely near-term demand for each zone?
- Which alerts deserve immediate field inspection?

In practical terms, the app:

- ingests or simulates smart meter readings
- groups them by meter, transformer, and zone
- scores anomaly risk using an ensemble approach
- exposes that risk through APIs and a React dashboard
- estimates likely revenue loss based on tariff categories
- generates PDF inspection briefs for suspicious cases
- provides forecast views and drill-down pages for zones and meters

---

## Problem Statement

Electricity utilities often have access to large volumes of meter data but struggle to turn it into operational action. Common pain points include:

- delayed detection of theft or tampering
- poor visibility into zone-level and transformer-level loss patterns
- difficulty prioritizing field investigations
- weak explainability for why a meter was flagged
- limited planning support for local demand forecasting

Urja-Setu addresses these gaps by combining anomaly detection, visual exploration, and inspection workflow support in a single platform.

---

## Key Capabilities

### 1. Grid Risk Dashboard

- summary KPIs for total meters, active alerts, zones at risk, forecast accuracy, and estimated loss
- Bengaluru zone risk visualization
- recent alert and forecast views
- live simulated stream over WebSocket

### 2. Anomaly Management

- filterable anomaly list
- alert detail panel with score breakdown and explanations
- status update workflow for review and resolution
- inspection brief generation
- downloadable PDF brief

### 3. Forecasting

- zone-wise demand forecast views
- predicted versus actual comparisons
- forecast intervals and attention-weight payload support

### 4. Zone Explorer

- zone list ordered by risk
- map navigation into zone detail
- transformer summary, alert summary, and forecast points

### 5. Meter Drill-Down

- meter metadata
- historical readings
- peer-average comparison
- anomaly history context

### 6. Revenue Protection

- tariff-aware loss estimation
- structured field-ready inspection brief content
- legal reference placeholder for Electricity Act workflow support

---

## Screens and User Journey

The frontend currently exposes these routes:

| Route | Purpose |
|---|---|
| `/dashboard` | Main KPI, risk, and live operations view |
| `/anomalies` | Anomaly queue and alert investigation workflow |
| `/forecasting` | Zone forecast exploration |
| `/zones` | Zone Explorer summary page |
| `/zones/:zoneId` | Detailed zone drill-down |
| `/meters/:meterId` | Detailed meter drill-down |

A typical operator journey looks like this:

1. Open the dashboard and identify risky zones or recent alerts.
2. Navigate to the anomalies page and inspect high-severity cases.
3. Open an anomaly detail, review model signals and meter history.
4. Generate an inspection brief for the case.
5. Download the brief and hand it to the field team.
6. Review zone or meter drill-downs for additional context.
7. Use forecasts to understand local demand trends and planning implications.

---

## High-Level Design HLD

At a high level, the system is split into five layers:

### 1. Presentation Layer

- React 18 application
- Vite dev/build tooling
- React Router for page navigation
- TanStack Query for API state management
- Deck.gl + MapLibre for zone risk visualization
- Recharts for time-series and forecast charts

### 2. API and Application Layer

- FastAPI service exposing REST endpoints
- route modules for dashboard, anomalies, forecasts, meters, and zones
- service layer for revenue estimation and inspection brief generation
- WebSocket endpoint for simulated live readings

### 3. ML Runtime Layer

- Isolation Forest wrapper for point anomaly scoring
- LSTM Autoencoder wrapper for sequence anomaly scoring
- ensemble scorer that merges model outputs with configurable weights
- heuristic fallbacks when trained artifacts are missing

### 4. Persistence Layer

- PostgreSQL for zones, transformers, meters, readings, anomalies, forecasts, and briefs
- SQLAlchemy ORM models and async session management
- Alembic for schema migrations

### 5. Infrastructure Layer

- Docker Compose to boot the entire stack
- backend container, frontend container, Postgres, and Redis
- Redis is provisioned for future caching or pub/sub use, though the current code path does not rely on it heavily yet

---

## Architecture Diagram

### System Architecture

```mermaid
flowchart LR
    U["Operator / Analyst"] --> FE["React + Vite Frontend<br/>Dashboard, Zones, Anomalies, Forecasting"]
    FE --> REST["REST API Calls"]
    FE --> WS["WebSocket Live Feed"]

    REST --> API["FastAPI Backend"]
    WS --> API

    API --> ROUTES["API Layer<br/>dashboard, zones, meters, anomalies, forecasts"]
    API --> SERVICES["Service Layer<br/>revenue estimation, brief generation"]
    API --> ML["ML Runtime Layer<br/>Isolation Forest, LSTM-AE, Ensemble Scorer"]
    API --> DB["PostgreSQL"]
    API -. infra/config .-> REDIS["Redis"]

    ML --> ART["Optional ML Artifacts<br/>ml/data/models"]
    SERVICES --> PDF["Inspection Brief PDF Output"]
    SEED["Runtime Seed Script<br/>backend/app/seed_data.py"] --> DB
    TRAIN["Offline ML Workspace<br/>synthetic generation + training"] --> ART
```

### Deployment / Container View

```mermaid
flowchart TB
    subgraph USER["User Side"]
        BROWSER["Browser"]
    end

    subgraph APP["Urja-Setu Docker Compose Stack"]
        FRONTEND["frontend container<br/>React + Vite :5173"]
        BACKEND["backend container<br/>FastAPI + Uvicorn :8000"]
        POSTGRES["db container<br/>PostgreSQL 16 :5432"]
        REDIS["redis container<br/>Redis 7 :6379"]
        MODELS["Mounted Model Directory<br/>./ml/data/models"]
    end

    BROWSER --> FRONTEND
    FRONTEND --> BACKEND
    BACKEND --> POSTGRES
    BACKEND -. optional/currently light usage .-> REDIS
    BACKEND --> MODELS
```

---

## Application Flow

### Operational flow

```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant API
    participant DB
    participant ML
    participant Brief

    User->>Frontend: Open dashboard or anomaly views
    Frontend->>API: Request summary / zones / anomalies / forecasts
    API->>DB: Query zones, meters, readings, alerts, forecasts
    DB-->>API: Structured records
    API-->>Frontend: JSON responses

    User->>Frontend: Open anomaly detail
    Frontend->>API: GET /api/anomalies/{id}
    API->>DB: Load alert, meter, peer context
    DB-->>API: Alert detail data
    API-->>Frontend: Detailed explanation payload

    User->>Frontend: Generate brief
    Frontend->>API: POST /api/anomalies/{id}/generate-brief
    API->>ML: Use existing scores/explanations
    API->>Brief: Build structured brief + PDF
    Brief-->>API: Saved brief path
    API->>DB: Store inspection_brief
    API-->>Frontend: Brief metadata + download path
```

### Data and model flow

```mermaid
flowchart TD
    A["Synthetic data generation or seeded runtime data"] --> B["Meter, transformer, and zone records"]
    B --> C["Feature engineering"]
    C --> D["Isolation Forest scoring"]
    C --> E["LSTM Autoencoder scoring"]
    B --> F["Energy-balance style signal"]
    D --> G["Weighted ensemble scorer"]
    E --> G
    F --> G
    G --> H["Anomaly severity + explanation"]
    H --> I["UI alerts + PDF inspection briefs"]
```

---

## Low-Level Design LLD

### Backend modules

| Module | Responsibility |
|---|---|
| `backend/app/main.py` | FastAPI app bootstrap, CORS, lifespan startup, model loading, WebSocket |
| `backend/app/config.py` | Environment-driven settings |
| `backend/app/database.py` | Async engine, session factory, DB initialization |
| `backend/app/api/dashboard.py` | Dashboard summary and zone risk map APIs |
| `backend/app/api/anomalies.py` | Anomaly list, detail, feedback, brief generation, brief download |
| `backend/app/api/forecasts.py` | Zone and all-zone forecast APIs |
| `backend/app/api/meters.py` | Meter list, detail, readings |
| `backend/app/api/zones.py` | Zone list and zone detail |
| `backend/app/models/*` | SQLAlchemy ORM entities |
| `backend/app/schemas/*` | Pydantic response/request models |
| `backend/app/services/revenue_service.py` | Revenue loss estimation based on tariff and peer gap |
| `backend/app/services/brief_service.py` | Inspection brief assembly and PDF generation |
| `backend/app/ml/*` | ML wrappers, LSTM architecture, ensemble logic |
| `backend/app/seed_data.py` | Self-contained synthetic runtime seed script |

### Frontend modules

| Module | Responsibility |
|---|---|
| `frontend/src/App.jsx` | Router configuration and lazy-loaded page wiring |
| `frontend/src/hooks/useApi.js` | Query hooks for dashboard, anomalies, forecasts, meters, zones |
| `frontend/src/hooks/useLiveStream.js` | Live WebSocket data subscription |
| `frontend/src/utils/api.js` | Axios instance and API base URL configuration |
| `frontend/src/pages/Dashboard.jsx` | Main operational dashboard |
| `frontend/src/pages/Anomalies.jsx` | Alert queue page |
| `frontend/src/pages/Forecasting.jsx` | Forecast page |
| `frontend/src/pages/Zones.jsx` | Zone Explorer summary page |
| `frontend/src/pages/ZoneDetail.jsx` | Zone drill-down page |
| `frontend/src/pages/MeterDetail.jsx` | Meter drill-down page |
| `frontend/src/components/Map/BengaluruMap.jsx` | Zone map visualization |
| `frontend/src/components/Anomalies/AnomalyDetail.jsx` | Alert detail panel |
| `frontend/src/components/Charts/ForecastChart.jsx` | Forecast chart rendering |
| `frontend/src/components/Cards/*` | KPI and status card components |

### ML workspace modules

| Module | Responsibility |
|---|---|
| `ml/src/data_generator.py` | Offline synthetic dataset generation |
| `ml/src/feature_engineering.py` | Feature extraction for model training |
| `ml/scripts/generate_synthetic_data.py` | Generate offline datasets |
| `ml/scripts/train_isolation_forest.py` | Train Isolation Forest artifact |
| `ml/scripts/train_lstm_ae.py` | Train LSTM Autoencoder artifact |
| `ml/scripts/train_tft.py` | Train or export forecasting surrogate metadata |
| `ml/data/models/` | Trained model output directory |
| `ml/data/synthetic/` | Generated CSV bundle directory |

---

## Data Model

The current schema revolves around these core entities:

| Entity | Description |
|---|---|
| `zones` | Bengaluru operating zones with risk score and coordinates |
| `transformers` | Transformer assets tied to a zone |
| `meters` | Smart meter metadata tied to a transformer |
| `meter_readings` | Time-series consumption and electrical readings |
| `anomaly_alerts` | Flagged suspicious meter events with model scores |
| `forecast_results` | Forecast output for each zone |
| `inspection_briefs` | Generated inspection brief payload and PDF path |

Entity relationships:

- one zone has many transformers
- one transformer has many meters
- one meter has many readings
- one meter can have many anomaly alerts
- one zone can have many forecast results
- one anomaly alert can have one or more generated brief records over time

---

## API Surface

### Dashboard

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/dashboard/summary` | `GET` | KPI summary |
| `/api/dashboard/zone-risk-map` | `GET` | Map-friendly zone risk payload |

### Anomalies

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/anomalies` | `GET` | List anomaly alerts |
| `/api/anomalies/{alert_id}` | `GET` | Detailed anomaly drill-down |
| `/api/anomalies/{alert_id}/feedback` | `PATCH` | Update status or inspector notes |
| `/api/anomalies/{alert_id}/generate-brief` | `POST` | Generate inspection brief |
| `/api/briefs/{brief_id}/download` | `GET` | Download generated brief PDF |

### Forecasts

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/forecasts/zone/{zone_id}` | `GET` | Zone-level forecast |
| `/api/forecasts/zones/all/latest` | `GET` | Latest forecast snapshot for all zones |

### Meters

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/meters` | `GET` | Meter list |
| `/api/meters/{meter_id}` | `GET` | Meter detail |
| `/api/meters/{meter_id}/readings` | `GET` | Meter readings with peer context |

### Zones

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/zones` | `GET` | All zones ordered by risk |
| `/api/zones/{zone_id}` | `GET` | Zone detail including transformers and alerts |

### Platform utilities

| Endpoint | Method | Purpose |
|---|---|---|
| `/health` | `GET` | Service health check |
| `/docs` | `GET` | Swagger UI |
| `/redoc` | `GET` | ReDoc |
| `/ws/live` | `WS` | Simulated real-time event stream |

---

## Tech Stack

| Layer | Tools |
|---|---|
| Frontend | React 18, Vite 5, React Router, TanStack Query, Axios |
| Visualization | Deck.gl, MapLibre GL, Recharts, Lucide React |
| Backend | FastAPI, Pydantic, SQLAlchemy Async, Alembic, Uvicorn |
| Database | PostgreSQL 16 |
| Cache / future infra | Redis 7 |
| ML runtime | scikit-learn, PyTorch, NumPy, Pandas, Joblib |
| Document generation | ReportLab |
| DevOps | Docker, Docker Compose |

---

## Dependencies and Libraries

### Backend Python dependencies

Defined in [`backend/requirements.txt`](backend/requirements.txt):

- `fastapi==0.115.6`
- `uvicorn[standard]==0.34.0`
- `pydantic==2.10.0`
- `pydantic-settings==2.7.0`
- `sqlalchemy[asyncio]==2.0.36`
- `asyncpg==0.30.0`
- `alembic==1.14.0`
- `redis[hiredis]==5.2.0`
- `scikit-learn==1.5.2`
- `torch==2.5.1`
- `numpy==1.26.4`
- `pandas==2.2.3`
- `joblib==1.4.2`
- `reportlab==4.2.5`
- `python-multipart==0.0.18`
- `httpx==0.28.0`
- `websockets==13.1`
- `aiofiles==24.1.0`

### Frontend dependencies

Defined in [`frontend/package.json`](frontend/package.json):

- `react`
- `react-dom`
- `react-router-dom`
- `@tanstack/react-query`
- `axios`
- `@deck.gl/core`
- `@deck.gl/layers`
- `@deck.gl/aggregation-layers`
- `@deck.gl/react`
- `react-map-gl`
- `maplibre-gl`
- `recharts`
- `lucide-react`

### Frontend development dependencies

- `vite`
- `@vitejs/plugin-react`

### ML workspace dependencies

Defined in [`ml/requirements.txt`](ml/requirements.txt):

- `numpy==1.26.4`
- `pandas==2.2.3`
- `scikit-learn==1.5.2`
- `torch==2.5.1`
- `joblib==1.4.2`

---

## Data Source and Kaggle Note

### Current default data source in this repository

This repository is **synthetic-data first**.

The shipped experience does **not** currently bundle a Kaggle dataset or live BESCOM production feed. Instead:

- `backend/app/seed_data.py` creates a self-contained demo dataset for runtime use
- `ml/src/data_generator.py` creates offline synthetic CSV bundles for training and experiments
- the synthetic data reflects Bengaluru-inspired zones, loads, tariff categories, and anomaly patterns

This choice exists because real utility theft or smart meter datasets are usually private, sensitive, or unavailable in a directly reusable form.

### What the runtime seed script generates

The runtime seed path currently creates approximately:

- 8 Bengaluru-inspired zones
- 10 to 15 transformers per zone
- 1,000 smart meters
- roughly 30 days of hourly readings for speed and demo practicality
- anomaly alerts for about 10% of meters
- forecast rows for each zone

### What the offline ML workspace is for

The `ml/` directory is more training-oriented and is intended for:

- synthetic dataset generation
- point-feature extraction
- sequence generation for LSTM-based anomaly detection
- training model artifacts that can later be mounted into the backend

### Kaggle note

If you want to use data from Kaggle, the safest README claim is:

- Kaggle data is **not wired into the current repo by default**
- Kaggle or other public datasets can be adapted into this project by transforming them into the logical entities used here: `zones`, `transformers`, `meters`, `meter_readings`, and optionally `forecast_results`

Recommended integration path for Kaggle data:

1. download and inspect the Kaggle dataset externally
2. normalize columns into the schema expected by this project
3. generate compatible CSVs or a custom import script
4. replace or extend the seed/import logic
5. retrain artifacts in `ml/`

---

## ML Pipeline and Runtime Behavior

### Ensemble scoring

The platform combines three signals:

- Isolation Forest score
- LSTM Autoencoder score
- energy-balance style score

Default ensemble weights:

- Isolation Forest: `0.30`
- LSTM Autoencoder: `0.35`
- Energy Balance: `0.35`

Default thresholds:

- `>= 0.85` critical
- `>= 0.70` high
- `>= 0.60` medium
- below `0.60` low

### Supported anomaly patterns

The synthetic and seeded logic models patterns such as:

- sudden drop
- gradual drift
- periodic bypass
- load mismatch
- flat line

### Runtime fallback behavior

The backend is designed to stay functional even without trained artifact files:

- if `ml/data/models/isolation_forest.pkl` is missing, the backend uses heuristic anomaly scoring
- if `ml/data/models/lstm_ae.pt` or the threshold file is missing, the backend uses heuristic sequence scoring
- the UI and APIs still work in this fallback mode

This is useful for demos, fresh clones, and environments where ML artifacts have not yet been trained.

### Revenue estimation logic

Revenue loss estimation uses:

- peer-average expected consumption
- actual observed consumption
- tariff category
- detected anomaly duration window

The service then estimates:

`Revenue Loss = max(peer_avg - actual_avg, 0) x tariff x duration`

### Brief generation

The inspection brief service:

- enriches anomaly context with meter, transformer, and zone information
- adds revenue estimation
- adds legal and recommended action placeholders
- renders a PDF with ReportLab

---

## Repository Structure

```text
Urja-Setu/
├── backend/                  # FastAPI app, SQLAlchemy models, services, ML runtime wrappers
├── frontend/                 # React/Vite application
├── ml/                       # Offline synthetic data and training workspace
├── docs/                     # Design and implementation plans
├── docker-compose.yml        # Full local stack definition
├── .env.example              # Reference environment variables
├── README.md                 # Project guide
└── IMPLEMENTATION_STATUS.md  # Snapshot of implementation progress
```

---

## Docker Setup

The repository ships with a Compose-based multi-service setup.

### Services

| Service | Source | Purpose | Port |
|---|---|---|---|
| `db` | `postgres:16-alpine` | Primary relational database | `5432` |
| `redis` | `redis:7-alpine` | Future-ready cache / infra service | `6379` |
| `backend` | built from `backend/Dockerfile` | FastAPI API server | `8000` |
| `frontend` | built from `frontend/Dockerfile` | React dev server | `5173` |

### Dockerfiles

#### Backend image

[`backend/Dockerfile`](backend/Dockerfile)

- base image: `python:3.11-slim`
- installs system packages: `gcc`, `libpq-dev`
- installs Python dependencies from `backend/requirements.txt`
- exposes port `8000`

#### Frontend image

[`frontend/Dockerfile`](frontend/Dockerfile)

- base image: `node:20-alpine`
- installs npm dependencies from `frontend/package.json`
- runs Vite dev server on port `5173`

### Compose startup behavior

When `backend` starts in Docker Compose, it runs:

1. `alembic upgrade head`
2. `python -m app.seed_data`
3. `uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload`

That means the stack is designed to:

- migrate the schema
- seed demo data
- boot the API

The backend also mounts:

- `./ml/data/models` into `/app/ml_models`

So if trained artifacts exist locally, the API can load them automatically.

### Docker image note

The repo currently uses:

- published base images for Postgres and Redis
- locally built application images for backend and frontend

It does **not** currently publish custom application images to Docker Hub or another registry from within this repository.

---

## Environment Variables

Reference values live in [`.env.example`](.env.example).

| Variable | Purpose | Default / Typical Value |
|---|---|---|
| `DATABASE_URL` | Postgres connection string | `postgresql+asyncpg://urjasetu:urjasetu_dev@localhost:5432/urjasetu` |
| `REDIS_URL` | Redis connection string | `redis://localhost:6379/0` |
| `MODEL_DIR` | Path to ML artifacts | `./ml/data/models` or `/app/ml_models` in Docker |
| `DEBUG` | Backend debug / SQL echo mode | `true` or `false` |
| `CORS_ORIGINS` | Allowed frontend origins | `["http://localhost:5173","http://localhost:3000"]` |
| `WEIGHT_IF` | Ensemble weight for Isolation Forest | `0.30` |
| `WEIGHT_LSTM` | Ensemble weight for LSTM AE | `0.35` |
| `WEIGHT_EB` | Ensemble weight for energy balance | `0.35` |
| `THRESHOLD_AUTO_ALERT` | Critical alert threshold | `0.85` |
| `THRESHOLD_REVIEW` | Review threshold | `0.60` |
| `VITE_API_URL` | Frontend API base URL | `http://localhost:8000/api` |

---

## How to Run

### Prerequisites

For Docker-based setup:

- Docker
- Docker Compose

For local non-Docker setup:

- Python 3.11+
- Node.js 20+
- PostgreSQL 16+
- Redis 7+

### Option 1: Run with Docker Compose

```bash
git clone <your-repo-url>
cd Urja-Setu
docker compose up --build
```

What happens:

- Postgres starts
- Redis starts
- backend image builds and starts
- migrations run automatically
- demo data is seeded automatically
- frontend image builds and starts

To stop:

```bash
docker compose down
```

To stop and remove the persisted database volume:

```bash
docker compose down -v
```

### Option 2: Run locally without Docker

#### 1. Start Postgres and Redis

Make sure you have local services running that match the defaults in `.env.example`, or export your own environment variables.

#### 2. Run the backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python -m app.seed_data
uvicorn app.main:app --reload
```

#### 3. Run the frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

### Option 3: Run optional ML workspace

This step is optional. The app works without trained artifacts because it has heuristic fallbacks.

```bash
cd ml
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/generate_synthetic_data.py
python scripts/train_isolation_forest.py
python scripts/train_lstm_ae.py
python scripts/train_tft.py
```

After artifacts are created under `ml/data/models`, the backend can load them if `MODEL_DIR` points there.

### Frontend production build

```bash
cd frontend
npm run build
```

### Backend health verification

```bash
curl http://localhost:8000/health
```

Expected response:

```json
{
  "status": "ok",
  "service": "urja-setu-api",
  "version": "1.0.0"
}
```

---

## Useful URLs

| URL | Purpose |
|---|---|
| `http://localhost:5173` | Frontend app |
| `http://localhost:8000/health` | Backend health |
| `http://localhost:8000/docs` | Swagger UI |
| `http://localhost:8000/redoc` | ReDoc |
| `ws://localhost:8000/ws/live` | Live simulated stream |

---

## Current Scope and Limitations

- The repo is optimized for demo and development use, not hardened production deployment.
- Redis is provisioned but not yet deeply integrated into current application logic.
- The default runtime dataset is synthetic, not real BESCOM operational data.
- No Kaggle dataset is bundled directly in the repository.
- ML artifacts are optional; heuristic fallbacks are used when trained files are absent.
- The backend seed script favors reasonable runtime speed over massive long-history data volume.
- Security, authentication, role-based access control, observability, and production scheduling are not fully implemented yet.

---

## Documentation

Detailed design and implementation notes live in [`docs/`](docs/):

- [Backend LLD](docs/plan-01-backend-lld.md)
- [Frontend LLD](docs/plan-02-frontend-lld.md)
- [ML Pipeline LLD](docs/plan-03-ml-pipeline.md)
- [DevOps and Delivery Plan](docs/plan-04-devops-setup.md)

Implementation snapshot:

- [Implementation Status](IMPLEMENTATION_STATUS.md)

---

## Summary

Urja-Setu is a full-stack smart meter intelligence platform that turns meter behavior into operational insight. It gives utilities a way to:

- detect suspicious consumption patterns
- understand zone and transformer risk
- estimate likely revenue leakage
- generate field inspection briefs
- visualize local demand and forecast trends

It is ready to run locally with Docker Compose, works even without trained ML artifacts, and provides a clear path for future integration with external or Kaggle-style datasets after schema normalization.

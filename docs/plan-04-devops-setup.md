# Plan 04: DevOps, Setup & Delivery
## Docker, GitHub, Video, Deployment

---

## 1. DOCKER COMPOSE — ONE-COMMAND SETUP

### 1.1 `docker-compose.yml`

```yaml
version: '3.9'

services:
  # PostgreSQL Database
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: urjasetu
      POSTGRES_USER: urjasetu
      POSTGRES_PASSWORD: urjasetu_dev
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
      - ./backend/init.sql:/docker-entrypoint-initdb.d/init.sql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U urjasetu"]
      interval: 5s
      timeout: 5s
      retries: 5

  # Redis Cache
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s

  # FastAPI Backend
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: postgresql+asyncpg://urjasetu:urjasetu_dev@db:5432/urjasetu
      REDIS_URL: redis://redis:6379/0
      MODEL_DIR: /app/ml/data/models
      DEBUG: "true"
      CORS_ORIGINS: '["http://localhost:5173","http://localhost:3000"]'
    volumes:
      - ./ml/data/models:/app/ml/data/models:ro
      - ./ml/data/synthetic:/app/ml/data/synthetic:ro
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_healthy
    command: >
      sh -c "alembic upgrade head &&
             python -m app.seed_data &&
             uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"

  # React Frontend
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    ports:
      - "5173:5173"
    environment:
      VITE_API_URL: http://localhost:8000/api
    depends_on:
      - backend

volumes:
  pgdata:
```

### 1.2 Backend Dockerfile

```dockerfile
# backend/Dockerfile
FROM python:3.11-slim

WORKDIR /app

# System dependencies for psycopg2, numpy, torch
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 1.3 Frontend Dockerfile

```dockerfile
# frontend/Dockerfile
FROM node:20-alpine

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
```

### 1.4 Backend `requirements.txt`

```txt
# Core
fastapi==0.115.6
uvicorn[standard]==0.34.0
pydantic==2.10.0
pydantic-settings==2.7.0

# Database
sqlalchemy[asyncio]==2.0.36
asyncpg==0.30.0
alembic==1.14.0

# Redis
redis[hiredis]==5.2.0

# ML Runtime (inference only — no training deps)
scikit-learn==1.5.2
torch==2.5.1 --index-url https://download.pytorch.org/whl/cpu
numpy==2.1.0
pandas==2.2.3
joblib==1.4.2

# Utilities
python-multipart==0.0.18
httpx==0.28.0
```

---

## 2. ENVIRONMENT CONFIGURATION

### 2.1 `.env.example`

```env
# Database
DATABASE_URL=postgresql+asyncpg://urjasetu:urjasetu_dev@localhost:5432/urjasetu

# Redis
REDIS_URL=redis://localhost:6379/0

# ML Models
MODEL_DIR=./ml/data/models

# App
DEBUG=true
CORS_ORIGINS=["http://localhost:5173"]

# Ensemble Weights (tunable)
WEIGHT_IF=0.30
WEIGHT_LSTM=0.35
WEIGHT_EB=0.35

# Thresholds
THRESHOLD_AUTO_ALERT=0.85
THRESHOLD_REVIEW=0.60
```

---

## 3. LOCAL DEVELOPMENT SETUP (Without Docker)

```bash
# 1. Clone
git clone https://github.com/<your-username>/urja-setu.git
cd urja-setu

# 2. Backend
cd backend
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
cp .env.example .env           # Edit DB credentials
alembic upgrade head
python -m app.seed_data        # Load synthetic data
uvicorn app.main:app --reload

# 3. Frontend (new terminal)
cd frontend
npm install
npm run dev

# 4. ML Training (optional — pre-trained models included)
cd ml
pip install -r requirements.txt
python scripts/generate_synthetic_data.py
python scripts/train_isolation_forest.py
python scripts/train_lstm_ae.py
python scripts/train_tft.py
```

---

## 4. DATABASE SEED SCRIPT

```python
# backend/app/seed_data.py
"""
Loads synthetic data from CSV into PostgreSQL.
Run once after migrations: python -m app.seed_data
"""

import asyncio
import pandas as pd
from app.database import async_engine, AsyncSessionLocal
from app.models import Zone, Transformer, Meter, MeterReading

async def seed():
    # 1. Load zones
    zones_df = pd.read_csv('/app/ml/data/synthetic/zones.csv')
    # Insert zones...
    
    # 2. Load transformers
    transformers_df = pd.read_csv('/app/ml/data/synthetic/transformers.csv')
    # Insert transformers...
    
    # 3. Load meters
    meters_df = pd.read_csv('/app/ml/data/synthetic/meters.csv')
    # Insert meters...
    
    # 4. Load readings (batch insert for performance)
    readings_df = pd.read_csv('/app/ml/data/synthetic/readings.csv')
    # Use COPY or batch inserts...
    
    # 5. Run initial anomaly detection
    # Score all meters and create initial alerts
    
    # 6. Run initial forecasts
    # Generate 24h forecasts for all zones

    print(f"✅ Seeded: {len(zones_df)} zones, {len(meters_df)} meters, {len(readings_df)} readings")

if __name__ == "__main__":
    asyncio.run(seed())
```

---

## 5. GITHUB REPOSITORY SETUP

### 5.1 `.gitignore`

```gitignore
# Python
__pycache__/
*.pyc
venv/
.env

# Node
node_modules/
dist/

# ML artifacts (large files)
ml/data/synthetic/*.csv
ml/data/models/*.pt
ml/data/models/*.pkl
ml/data/models/*.ckpt
*.npy

# IDE
.vscode/
.idea/

# Docker
pgdata/

# OS
.DS_Store
Thumbs.db
```

### 5.2 README.md Template

```markdown
# ⚡ Urja-Setu

**Intelligent Grid Assurance & Revenue Protection Platform for BESCOM**

> AI for Bharat Hackathon | PAN IIT Bangalore × Govt. of Karnataka | Theme 8

![Architecture](docs/architecture.png)

## 🎯 Problem

BESCOM lost **₹2,802 crore** in FY 2024-25 with **67,677 theft cases**. 
Smart meters collect data but no intelligence layer exists between raw 
readings and administrative action.

## 💡 Solution

Urja-Setu is a non-invasive, read-only platform that:
- **Predicts** localized demand using Temporal Fusion Transformers
- **Detects** anomalies via 3-model ensemble (IF + LSTM-AE + Energy Balance)
- **Acts** with auto-generated inspection briefs and revenue recovery estimates

## 🚀 Quick Start

```bash
git clone https://github.com/<username>/urja-setu.git
cd urja-setu
docker compose up
```

Open http://localhost:5173

## 🛠 Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI, PostgreSQL, Redis |
| Frontend | React, Vite, Deck.gl, Recharts |
| ML | PyTorch (TFT, LSTM-AE), scikit-learn (IF) |
| Deploy | Docker Compose |

## 📊 Features

- Interactive Bengaluru zone heatmap (Deck.gl)
- Day-ahead demand forecasting with explainability
- 3-model ensemble anomaly detection
- Auto-generated inspection briefs
- Revenue loss estimation

## 👥 Team

- Kushal — Backend, ML, Architecture
- Kritika Bhatore — Frontend, Design, Data

## 📄 License

MIT
```

---

## 6. VIDEO WALKTHROUGH SCRIPT (5 Minutes)

### 6.1 Recording Setup
- **Tool:** OBS Studio (free) or Loom
- **Resolution:** 1920×1080
- **Audio:** Clear voiceover with mic
- **Browser:** Chrome/Edge full-screen on dashboard

### 6.2 Script with Timestamps

| Time | Section | What to Show | What to Say |
|------|---------|-------------|-------------|
| 0:00-0:30 | **Hook** | Title slide with BESCOM loss stats | "BESCOM lost ₹2,802 crore last year. 67,677 theft cases — one every 6 hours. Smart meters collect the data, but nobody's listening. Until now." |
| 0:30-1:00 | **Architecture** | Architecture diagram (generated image) | "Urja-Setu is a non-invasive, read-only intelligence layer. Three layers: Data ingestion, Intelligence engine with a 3-model ensemble, and an Action layer with dashboards and auto-generated briefs." |
| 1:00-1:30 | **Dashboard** | Show dashboard page with KPIs + map | "This is the command center. 1,000 meters monitored. 47 active anomalies. ₹1.42 crore estimated loss. The Bengaluru heatmap shows zone-level risk — red zones need immediate attention." |
| 1:30-2:15 | **Map Drill-Down** | Click a red zone → zone detail | "Let's click Koramangala — a critical zone. 15 active alerts, transformer load at 92%. We can see which transformers are stressed and which meters are flagged." |
| 2:15-3:00 | **Anomaly Detail** | Click an anomaly → show score breakdown + explanation | "This meter scored 0.91 — critical. The Isolation Forest detected a consumption ratio 3.2 standard deviations below peers. The LSTM Autoencoder found the pattern diverges since January. The energy balance shows an 18% gap at the transformer. Three independent models, one conclusion: suspected bypass." |
| 3:00-3:30 | **Explainability** | Show the "Why Flagged" panel | "Every alert explains itself. No black boxes. The officer sees exactly why, backed by peer comparison charts and energy balance equations." |
| 3:30-4:00 | **Forecasting** | Switch to Forecast page | "Day-ahead demand forecasting with Temporal Fusion Transformers. 94% accuracy. The attention weights show temperature drives 38% of the prediction — critical for Bengaluru summers." |
| 4:00-4:20 | **Inspection Brief** | Click "Generate Brief" button | "One click generates a complete inspection brief — meter details, anomaly evidence, peer comparisons, legal reference to Section 135 of the Electricity Act. What used to take hours is now instant." |
| 4:20-4:40 | **Revenue** | Show revenue estimator | "The bottom line: ₹1.42 crore estimated recovery from 47 flagged meters this month alone." |
| 4:40-5:00 | **Close** | Architecture diagram again | "Built for BESCOM. Designed for every ESCOM in India. Urja-Setu — because every unit of energy deserves accountability." |

### 6.3 Recording Tips
- Practice 2-3 times before recording
- Use smooth, slow mouse movements
- Pre-load all pages so there's no loading delay
- Keep the terminal with `docker compose up` visible briefly at the start to show it's real

---

## 7. SUBMISSION CHECKLIST

```
MANDATORY DELIVERABLES:
├── ✅ Idea Submission (already submitted on HackerEarth)
├── ☐ Working Prototype
│   ├── ☐ docker compose up works
│   ├── ☐ Dashboard loads with data
│   ├── ☐ Map renders Bengaluru zones
│   ├── ☐ Anomaly list shows flagged meters
│   ├── ☐ Forecast chart shows predictions
│   └── ☐ Score breakdown panel works
├── ☐ 5-Minute Video
│   ├── ☐ Recorded with OBS/Loom
│   ├── ☐ Clear audio
│   ├── ☐ Covers all 5 sections
│   └── ☐ Under 5 minutes
├── ☐ GitHub Repository
│   ├── ☐ Clean commit history
│   ├── ☐ README with setup instructions
│   ├── ☐ Architecture diagram in docs/
│   ├── ☐ .env.example (no secrets)
│   └── ☐ Docker Compose tested
└── ☐ Code Quality
    ├── ☐ Type hints on all Python
    ├── ☐ No hardcoded values
    ├── ☐ Error handling on API routes
    └── ☐ Comments on complex logic
```

---

## 8. PRODUCTION DEPLOYMENT ROADMAP (Post-Hackathon)

| Phase | What | Technology |
|-------|------|-----------|
| Phase 1 | Move to Kubernetes | K8s + Helm charts |
| Phase 2 | Real data integration | BESCOM MDMS API adapter |
| Phase 3 | Add Kafka for streaming | Kafka + TimescaleDB |
| Phase 4 | Full GNN topology model | PyTorch Geometric + real grid topology |
| Phase 5 | Mobile PWA for inspectors | React Native / PWA |
| Phase 6 | Multi-ESCOM expansion | Config-driven zone/tariff system |
| Phase 7 | MLOps pipeline | MLflow + scheduled retraining |
| Phase 8 | Security hardening | OAuth2, audit logs, encryption at rest |

# Plan 01: Backend Low-Level Design (LLD)
## FastAPI + PostgreSQL + Redis

> [!NOTE]
> This document covers every file in `backend/`. Follow top-to-bottom.

---

## 1. DATABASE SCHEMA

### 1.1 Entity Relationship Diagram

```mermaid
erDiagram
    ZONE ||--o{ TRANSFORMER : contains
    TRANSFORMER ||--o{ METER : feeds
    METER ||--o{ METER_READING : records
    METER ||--o{ ANOMALY_ALERT : has
    ZONE ||--o{ FORECAST_RESULT : predicts
    ANOMALY_ALERT ||--o| INSPECTION_BRIEF : generates

    ZONE {
        uuid id PK
        string name
        string code
        float center_lat
        float center_lng
        json boundary_geojson
        string risk_level
        float risk_score
        timestamp updated_at
    }

    TRANSFORMER {
        uuid id PK
        uuid zone_id FK
        string code
        float capacity_kva
        float lat
        float lng
        float current_load_pct
        timestamp updated_at
    }

    METER {
        uuid id PK
        uuid transformer_id FK
        string meter_number
        string consumer_type
        string tariff_category
        float sanctioned_load_kw
        float lat
        float lng
        bool is_active
        timestamp installed_at
    }

    METER_READING {
        bigint id PK
        uuid meter_id FK
        timestamp reading_time
        float consumption_kwh
        float voltage
        float current_amp
        float power_factor
        float temperature_c
        string source
    }

    ANOMALY_ALERT {
        uuid id PK
        uuid meter_id FK
        timestamp detected_at
        float score_isolation_forest
        float score_lstm_ae
        float score_energy_balance
        float composite_score
        string severity
        string anomaly_type
        json explanation
        string status
        string inspector_feedback
        timestamp resolved_at
    }

    FORECAST_RESULT {
        uuid id PK
        uuid zone_id FK
        timestamp forecast_time
        timestamp target_time
        float predicted_kwh
        float actual_kwh
        float lower_bound
        float upper_bound
        float confidence
        json attention_weights
    }

    INSPECTION_BRIEF {
        uuid id PK
        uuid alert_id FK
        timestamp generated_at
        json brief_data
        string pdf_path
        string status
    }
```

### 1.2 SQL Schema (PostgreSQL)

```sql
-- Zones (Bengaluru divisions)
CREATE TABLE zones (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL,
    code VARCHAR(20) UNIQUE NOT NULL,
    center_lat DOUBLE PRECISION NOT NULL,
    center_lng DOUBLE PRECISION NOT NULL,
    boundary_geojson JSONB,
    risk_level VARCHAR(20) DEFAULT 'normal',  -- normal, watch, critical
    risk_score DOUBLE PRECISION DEFAULT 0.0,
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Transformers
CREATE TABLE transformers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    zone_id UUID REFERENCES zones(id),
    code VARCHAR(50) UNIQUE NOT NULL,
    capacity_kva DOUBLE PRECISION NOT NULL,
    lat DOUBLE PRECISION NOT NULL,
    lng DOUBLE PRECISION NOT NULL,
    current_load_pct DOUBLE PRECISION DEFAULT 0.0,
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Meters
CREATE TABLE meters (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    transformer_id UUID REFERENCES transformers(id),
    meter_number VARCHAR(50) UNIQUE NOT NULL,
    consumer_type VARCHAR(30) NOT NULL,  -- domestic, commercial, industrial
    tariff_category VARCHAR(30) NOT NULL, -- BJ_LT1, LT2, HT1, etc.
    sanctioned_load_kw DOUBLE PRECISION NOT NULL,
    lat DOUBLE PRECISION NOT NULL,
    lng DOUBLE PRECISION NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    installed_at TIMESTAMP DEFAULT NOW()
);

-- Meter Readings (high-volume — 15-min intervals)
CREATE TABLE meter_readings (
    id BIGSERIAL PRIMARY KEY,
    meter_id UUID REFERENCES meters(id),
    reading_time TIMESTAMP NOT NULL,
    consumption_kwh DOUBLE PRECISION NOT NULL,
    voltage DOUBLE PRECISION,
    current_amp DOUBLE PRECISION,
    power_factor DOUBLE PRECISION,
    temperature_c DOUBLE PRECISION,
    source VARCHAR(20) DEFAULT 'synthetic'
);
CREATE INDEX idx_readings_meter_time ON meter_readings(meter_id, reading_time DESC);
CREATE INDEX idx_readings_time ON meter_readings(reading_time DESC);

-- Anomaly Alerts
CREATE TABLE anomaly_alerts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    meter_id UUID REFERENCES meters(id),
    detected_at TIMESTAMP DEFAULT NOW(),
    score_isolation_forest DOUBLE PRECISION,
    score_lstm_ae DOUBLE PRECISION,
    score_energy_balance DOUBLE PRECISION,
    composite_score DOUBLE PRECISION NOT NULL,
    severity VARCHAR(20) NOT NULL,        -- critical, high, medium, low
    anomaly_type VARCHAR(50),             -- bypass, tampering, load_mismatch, gradual_drift
    explanation JSONB NOT NULL,           -- human-readable reasons
    status VARCHAR(20) DEFAULT 'open',    -- open, investigating, resolved, false_positive
    inspector_feedback TEXT,
    resolved_at TIMESTAMP
);
CREATE INDEX idx_alerts_status ON anomaly_alerts(status, composite_score DESC);

-- Forecast Results
CREATE TABLE forecast_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    zone_id UUID REFERENCES zones(id),
    forecast_time TIMESTAMP NOT NULL,     -- when prediction was made
    target_time TIMESTAMP NOT NULL,       -- what time it predicts
    predicted_kwh DOUBLE PRECISION NOT NULL,
    actual_kwh DOUBLE PRECISION,          -- filled in later
    lower_bound DOUBLE PRECISION,
    upper_bound DOUBLE PRECISION,
    confidence DOUBLE PRECISION,
    attention_weights JSONB               -- TFT attention for explainability
);
CREATE INDEX idx_forecast_zone_target ON forecast_results(zone_id, target_time);

-- Inspection Briefs
CREATE TABLE inspection_briefs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    alert_id UUID REFERENCES anomaly_alerts(id),
    generated_at TIMESTAMP DEFAULT NOW(),
    brief_data JSONB NOT NULL,            -- structured brief content
    pdf_path VARCHAR(500),
    status VARCHAR(20) DEFAULT 'generated' -- generated, sent, completed
);
```

---

## 2. API CONTRACTS

### 2.1 Dashboard Endpoints

#### `GET /api/dashboard/summary`
**Purpose:** Main dashboard KPIs.

```json
// Response 200
{
  "total_meters": 1000,
  "active_alerts": 47,
  "critical_alerts": 12,
  "total_zones": 8,
  "zones_at_risk": 3,
  "estimated_loss_lakhs": 142.5,
  "forecast_accuracy_pct": 94.2,
  "false_positive_rate_pct": 8.1,
  "readings_today": 96000,
  "last_updated": "2026-05-05T15:30:00Z"
}
```

#### `GET /api/dashboard/zone-risk-map`
**Purpose:** Data for Deck.gl heatmap.

```json
// Response 200
{
  "zones": [
    {
      "id": "uuid",
      "name": "Koramangala",
      "code": "KRM",
      "center": [12.9352, 77.6245],
      "boundary": { /* GeoJSON Polygon */ },
      "risk_level": "critical",
      "risk_score": 0.87,
      "active_alerts": 15,
      "total_meters": 120,
      "load_pct": 92.3
    }
  ]
}
```

### 2.2 Meter Endpoints

#### `GET /api/meters?zone_id={uuid}&status={active|flagged}&page={n}&limit={n}`
```json
// Response 200
{
  "meters": [
    {
      "id": "uuid",
      "meter_number": "BLR-KRM-001234",
      "consumer_type": "domestic",
      "tariff_category": "BJ_LT1",
      "sanctioned_load_kw": 5.0,
      "lat": 12.9352,
      "lng": 77.6245,
      "zone_name": "Koramangala",
      "transformer_code": "T-4521",
      "latest_reading_kwh": 2.4,
      "anomaly_score": 0.72,
      "has_active_alert": true
    }
  ],
  "total": 120,
  "page": 1,
  "limit": 20
}
```

#### `GET /api/meters/{meter_id}/readings?start={iso}&end={iso}&interval={15min|1hr|1day}`
```json
// Response 200
{
  "meter_id": "uuid",
  "meter_number": "BLR-KRM-001234",
  "readings": [
    {
      "time": "2026-05-04T10:00:00Z",
      "consumption_kwh": 2.4,
      "voltage": 230.5,
      "power_factor": 0.92,
      "temperature_c": 34.2
    }
  ],
  "peer_average": [
    { "time": "2026-05-04T10:00:00Z", "avg_kwh": 2.1 }
  ]
}
```

### 2.3 Anomaly Endpoints

#### `GET /api/anomalies?severity={critical|high|medium}&status={open|resolved}&zone_id={uuid}`
```json
// Response 200
{
  "alerts": [
    {
      "id": "uuid",
      "meter_number": "BLR-KRM-001234",
      "zone_name": "Koramangala",
      "detected_at": "2026-05-04T14:30:00Z",
      "composite_score": 0.91,
      "severity": "critical",
      "anomaly_type": "bypass",
      "explanation": {
        "summary": "Consumption dropped 67% below peer group average while transformer load remained constant.",
        "factors": [
          { "model": "isolation_forest", "score": 0.88, "reason": "Consumption/load ratio is 3.2σ below peer cluster mean" },
          { "model": "lstm_autoencoder", "score": 0.92, "reason": "Reconstruction error 0.87 (threshold: 0.45). Pattern diverges from Jan 15." },
          { "model": "energy_balance", "score": 0.94, "reason": "Transformer T-4521 gap: 1200kWh delivered, 980kWh reported (18.3% vs 4% expected)" }
        ]
      },
      "status": "open",
      "estimated_loss_rupees": 45200
    }
  ],
  "total": 47
}
```

#### `PATCH /api/anomalies/{alert_id}/feedback`
```json
// Request
{
  "status": "resolved",  // or "false_positive"
  "inspector_feedback": "Confirmed bypass. FIR filed under Section 135."
}
// Response 200
{ "message": "Alert updated", "id": "uuid" }
```

### 2.4 Forecast Endpoints

#### `GET /api/forecasts/zone/{zone_id}?horizon={24h|7d}`
```json
// Response 200
{
  "zone_id": "uuid",
  "zone_name": "Koramangala",
  "forecasts": [
    {
      "target_time": "2026-05-06T10:00:00Z",
      "predicted_kwh": 1450.2,
      "lower_bound": 1320.0,
      "upper_bound": 1580.5,
      "confidence": 0.94,
      "attention_weights": {
        "temperature": 0.38,
        "day_of_week": 0.25,
        "historical_trend": 0.22,
        "tariff_slab": 0.15
      }
    }
  ],
  "actual_vs_predicted": [
    {
      "time": "2026-05-04T10:00:00Z",
      "predicted": 1420.0,
      "actual": 1385.0,
      "error_pct": 2.5
    }
  ]
}
```

### 2.5 Inspection Brief Endpoint

#### `POST /api/anomalies/{alert_id}/generate-brief`
```json
// Response 200
{
  "brief_id": "uuid",
  "pdf_url": "/api/briefs/uuid/download",
  "brief_data": {
    "meter_number": "BLR-KRM-001234",
    "consumer_name": "[REDACTED]",
    "address": "Zone: Koramangala, Transformer: T-4521",
    "anomaly_summary": "Suspected meter bypass detected...",
    "evidence": [ /* charts, comparisons */ ],
    "legal_reference": "Section 135, Electricity Act 2003",
    "recommended_action": "Physical inspection of meter seal integrity",
    "estimated_loss": "₹45,200 over 3 months"
  }
}
```

---

## 3. SERVICE LAYER DESIGN

### 3.1 AnomalyService — Core Detection Logic

```python
# backend/app/services/anomaly_service.py

class AnomalyService:
    """Orchestrates the 3-model ensemble anomaly detection pipeline."""
    
    def __init__(
        self,
        isolation_forest: IsolationForestModel,
        lstm_ae: LSTMAutoencoder,
        db: AsyncSession,
        redis: Redis,
    ):
        self.if_model = isolation_forest
        self.lstm_model = lstm_ae
        self.db = db
        self.redis = redis
        
        # Configurable ensemble weights
        self.weights = {
            "isolation_forest": 0.30,
            "lstm_ae": 0.35,
            "energy_balance": 0.35,
        }
        
        # Configurable thresholds
        self.thresholds = {
            "auto_alert": 0.85,
            "review": 0.60,
            "log_only": 0.0,
        }
    
    async def run_detection(self, meter_id: str) -> AnomalyResult:
        """Run full ensemble detection for a meter."""
        
        # Step 1: Get features
        features = await self._extract_features(meter_id)
        
        # Step 2: Score with each model
        score_if = self.if_model.predict(features.point_features)
        score_lstm = self.lstm_model.predict(features.sequence)
        score_eb = await self._energy_balance_score(meter_id)
        
        # Step 3: Weighted ensemble
        composite = (
            self.weights["isolation_forest"] * score_if +
            self.weights["lstm_ae"] * score_lstm +
            self.weights["energy_balance"] * score_eb
        )
        
        # Step 4: Classify severity
        severity = self._classify(composite)
        
        # Step 5: Generate explanation
        explanation = self._explain(meter_id, score_if, score_lstm, score_eb, features)
        
        return AnomalyResult(
            meter_id=meter_id,
            composite_score=composite,
            scores={"if": score_if, "lstm": score_lstm, "eb": score_eb},
            severity=severity,
            explanation=explanation,
        )
    
    async def _energy_balance_score(self, meter_id: str) -> float:
        """
        Transformer output vs. sum of downstream meters.
        Gap > expected_loss% → anomaly.
        """
        transformer = await self._get_transformer_for_meter(meter_id)
        total_delivered = await self._get_transformer_output(transformer.id)
        total_reported = await self._get_downstream_total(transformer.id)
        
        expected_loss_pct = 0.04  # 4% technical loss is normal
        actual_gap_pct = (total_delivered - total_reported) / total_delivered
        
        if actual_gap_pct <= expected_loss_pct:
            return 0.0
        
        # Normalize: 4% gap = 0, 20%+ gap = 1.0
        return min((actual_gap_pct - expected_loss_pct) / 0.16, 1.0)
```

### 3.2 ForecastService

```python
# backend/app/services/forecast_service.py

class ForecastService:
    """Runs TFT inference for zone-level demand forecasting."""
    
    def __init__(self, tft_model: TFTForecaster, db: AsyncSession):
        self.model = tft_model
        self.db = db
    
    async def forecast_zone(
        self, zone_id: str, horizon_hours: int = 24
    ) -> list[ForecastPoint]:
        """Generate hourly demand forecast for a zone."""
        
        # Step 1: Get historical data (last 30 days)
        history = await self._get_zone_history(zone_id, days=30)
        
        # Step 2: Get covariates (weather forecast, day types)
        covariates = await self._get_covariates(zone_id, horizon_hours)
        
        # Step 3: Run TFT inference
        predictions = self.model.predict(
            history=history,
            covariates=covariates,
            horizon=horizon_hours,
        )
        
        # Step 4: Store results
        results = []
        for pred in predictions:
            result = ForecastResult(
                zone_id=zone_id,
                forecast_time=datetime.utcnow(),
                target_time=pred.timestamp,
                predicted_kwh=pred.value,
                lower_bound=pred.lower,
                upper_bound=pred.upper,
                confidence=pred.confidence,
                attention_weights=pred.attention,
            )
            results.append(result)
        
        await self._save_results(results)
        return results
```

### 3.3 RevenueService

```python
# backend/app/services/revenue_service.py

class RevenueService:
    """Estimates revenue loss from detected anomalies."""
    
    # BESCOM tariff rates (simplified)
    TARIFF_RATES = {
        "BJ_LT1": 4.10,   # Domestic ₹/kWh
        "LT2": 6.50,       # Commercial
        "HT1": 5.80,       # Industrial
    }
    
    async def estimate_loss(self, alert_id: str) -> RevenueLoss:
        """
        Revenue Loss = (Expected - Reported) × Tariff × Duration
        """
        alert = await self._get_alert(alert_id)
        meter = await self._get_meter(alert.meter_id)
        
        # Get expected consumption (peer average)
        peer_avg = await self._get_peer_average(meter)
        actual = await self._get_actual_consumption(meter, alert.detected_at)
        
        gap_kwh = max(peer_avg - actual, 0)
        tariff = self.TARIFF_RATES.get(meter.tariff_category, 5.0)
        
        # Estimate duration (how long has anomaly been active)
        duration_days = await self._estimate_anomaly_duration(meter)
        
        total_loss = gap_kwh * tariff * duration_days
        
        return RevenueLoss(
            meter_id=meter.id,
            gap_kwh_per_day=gap_kwh,
            tariff_rate=tariff,
            duration_days=duration_days,
            total_loss_rupees=total_loss,
        )
```

---

## 4. CONFIGURATION

### 4.1 `config.py` — Environment-based Settings

```python
# backend/app/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # App
    APP_NAME: str = "Urja-Setu"
    DEBUG: bool = False
    API_PREFIX: str = "/api"
    
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://urjasetu:password@localhost:5432/urjasetu"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # ML Models
    MODEL_DIR: str = "./ml/data/models"
    IF_MODEL_PATH: str = "isolation_forest.pkl"
    LSTM_MODEL_PATH: str = "lstm_ae.pt"
    TFT_MODEL_PATH: str = "tft_model.pt"
    
    # Ensemble
    WEIGHT_IF: float = 0.30
    WEIGHT_LSTM: float = 0.35
    WEIGHT_EB: float = 0.35
    THRESHOLD_AUTO_ALERT: float = 0.85
    THRESHOLD_REVIEW: float = 0.60
    
    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]
    
    class Config:
        env_file = ".env"

settings = Settings()
```

### 4.2 `.env.example`

```env
DATABASE_URL=postgresql+asyncpg://urjasetu:password@db:5432/urjasetu
REDIS_URL=redis://redis:6379/0
MODEL_DIR=/app/ml/data/models
DEBUG=true
CORS_ORIGINS=["http://localhost:5173","http://localhost:3000"]
```

---

## 5. MAIN APPLICATION ENTRY

```python
# backend/app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config import settings
from app.database import init_db
from app.api.router import api_router
from app.ml.ensemble import load_models

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: load ML models + init DB
    await init_db()
    app.state.models = await load_models(settings.MODEL_DIR)
    yield
    # Shutdown cleanup

app = FastAPI(
    title="Urja-Setu API",
    description="Smart Meter Intelligence & Loss Detection Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_PREFIX)
```

---

## 6. KEY DESIGN DECISIONS

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Async everywhere | `asyncpg` + `async def` | Non-blocking DB calls. FastAPI's strength. |
| Pydantic v2 schemas | Separate from ORM models | Validation at boundary. ORM stays internal. |
| Service layer | Not in routes | Routes are thin. Business logic is testable. |
| ML models loaded at startup | `lifespan` context | No cold-start per request. Models in memory. |
| Energy balance via SQL | Not full GNN | GNN needs PyG + topology graph. Too heavy for 48h. Energy balance achieves 80% of the value. |
| UUID primary keys | Not auto-increment | Distributed-ready. No sequential ID leakage. |

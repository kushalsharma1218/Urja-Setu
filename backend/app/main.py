"""FastAPI application entry point."""
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import init_db
from app.api.router import api_router
from app.ml.isolation_forest import IsolationForestModel
from app.ml.lstm_autoencoder import LSTMAEModel
from app.ml.ensemble import EnsembleScorer

logging.basicConfig(level=logging.INFO, format="%(levelname)s │ %(name)s │ %(message)s")
logger = logging.getLogger("urja-setu")

# Global model registry (loaded once at startup)
_models: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load ML models and initialise DB on startup; cleanup on shutdown."""
    logger.info("🚀 Starting Urja-Setu API…")

    # Init DB (creates tables if they don't exist)
    await init_db()

    # Load ML models
    model_dir = settings.MODEL_DIR
    _models["if"] = IsolationForestModel(
        model_path=os.path.join(model_dir, settings.IF_MODEL_PATH)
    )
    _models["lstm"] = LSTMAEModel(
        model_path=os.path.join(model_dir, settings.LSTM_MODEL_PATH),
        threshold_path=os.path.join(model_dir, "lstm_ae_threshold.npy"),
    )
    _models["scorer"] = EnsembleScorer(
        weights={
            "isolation_forest": settings.WEIGHT_IF,
            "lstm_ae": settings.WEIGHT_LSTM,
            "energy_balance": settings.WEIGHT_EB,
        },
        thresholds={
            "critical": settings.THRESHOLD_AUTO_ALERT,
            "high": 0.70,
            "medium": settings.THRESHOLD_REVIEW,
        },
    )
    app.state.models = _models
    logger.info("✅ ML models loaded. API ready.")

    yield

    logger.info("👋 Shutting down Urja-Setu API.")


app = FastAPI(
    title="Urja-Setu API",
    description=(
        "Smart Meter Intelligence & Loss Detection Platform for BESCOM. "
        "Predicts demand, detects theft, generates inspection briefs."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount all API routes
app.include_router(api_router, prefix=settings.API_PREFIX)

# Also expose brief download at top-level /api/briefs path
from app.api.anomalies import router as anomalies_router  # noqa: E402
app.include_router(anomalies_router, prefix="/api/briefs", tags=["Briefs"], include_in_schema=False)


@app.get("/health")
async def health():
    """Health check — used by Docker Compose healthcheck."""
    return {"status": "ok", "service": "urja-setu-api", "version": "1.0.0"}


# ─────────────────────────────────────────────
# WebSocket — simulated live data stream
# ─────────────────────────────────────────────
import asyncio
import random
from datetime import datetime, timezone

active_connections: list[WebSocket] = []


@app.websocket("/ws/live")
async def live_stream(websocket: WebSocket):
    """
    Simulated real-time meter reading stream.
    Sends a new reading event every 3 seconds.
    """
    await websocket.accept()
    active_connections.append(websocket)
    logger.info("WebSocket client connected. Total: %d", len(active_connections))

    # Zone names for simulation
    zones = [
        "Koramangala", "HSR Layout", "BTM Layout", "Whitefield",
        "Jayanagar", "Electronic City", "Malleshwaram", "Indiranagar"
    ]
    anomaly_types = ["bypass", "tampering", "gradual_drift", "load_mismatch"]

    try:
        while True:
            # Simulate a meter reading event
            is_anomaly = random.random() < 0.12  # 12% anomaly rate
            zone = random.choice(zones)

            event = {
                "type": "reading",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "zone": zone,
                "meter_number": f"BLR-{zone[:3].upper()}-{random.randint(100000, 999999)}",
                "consumption_kwh": round(random.uniform(0.5, 15.0), 3),
                "voltage": round(random.uniform(220, 240), 1),
                "power_factor": round(random.uniform(0.85, 0.99), 3),
                "is_anomaly": is_anomaly,
                "anomaly_score": round(random.uniform(0.70, 0.97), 3) if is_anomaly else round(random.uniform(0.0, 0.45), 3),
                "anomaly_type": random.choice(anomaly_types) if is_anomaly else None,
            }

            await websocket.send_json(event)
            await asyncio.sleep(3)

    except WebSocketDisconnect:
        active_connections.remove(websocket)
        logger.info("WebSocket client disconnected. Total: %d", len(active_connections))
    except Exception as exc:
        logger.warning("WebSocket error: %s", exc)
        if websocket in active_connections:
            active_connections.remove(websocket)

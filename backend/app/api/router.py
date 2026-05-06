"""Main API router — aggregates all sub-routers."""
from fastapi import APIRouter
from app.api import dashboard, meters, zones, anomalies, forecasts

api_router = APIRouter()

api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
api_router.include_router(meters.router, prefix="/meters", tags=["Meters"])
api_router.include_router(zones.router, prefix="/zones", tags=["Zones"])
api_router.include_router(anomalies.router, prefix="/anomalies", tags=["Anomalies"])
api_router.include_router(forecasts.router, prefix="/forecasts", tags=["Forecasts"])

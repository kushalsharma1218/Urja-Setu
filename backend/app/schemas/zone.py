"""Pydantic schemas for Zone and Transformer responses."""
import uuid
from datetime import datetime
from pydantic import BaseModel


class TransformerOut(BaseModel):
    id: uuid.UUID
    zone_id: uuid.UUID
    code: str
    capacity_kva: float
    lat: float
    lng: float
    current_load_pct: float

    model_config = {"from_attributes": True}


class ZoneOut(BaseModel):
    id: uuid.UUID
    name: str
    code: str
    center_lat: float
    center_lng: float
    risk_level: str
    risk_score: float
    updated_at: datetime

    model_config = {"from_attributes": True}


class ZoneRiskItem(BaseModel):
    id: uuid.UUID
    name: str
    code: str
    center: list[float]          # [lat, lng]
    risk_level: str
    risk_score: float
    active_alerts: int
    total_meters: int
    load_pct: float


class ZoneRiskMapResponse(BaseModel):
    zones: list[ZoneRiskItem]


class ZoneDetailTransformerOut(BaseModel):
    id: uuid.UUID
    code: str
    capacity_kva: float
    lat: float
    lng: float
    current_load_pct: float
    meter_count: int
    active_alerts: int


class ZoneAlertSummaryOut(BaseModel):
    id: uuid.UUID
    meter_id: uuid.UUID
    meter_number: str
    anomaly_type: str | None = None
    severity: str
    status: str
    composite_score: float
    detected_at: datetime
    transformer_code: str | None = None


class ZoneForecastSummaryPointOut(BaseModel):
    target_time: datetime
    predicted_kwh: float
    actual_kwh: float | None = None
    lower_bound: float | None = None
    upper_bound: float | None = None


class ZoneDetailOut(BaseModel):
    id: uuid.UUID
    name: str
    code: str
    center_lat: float
    center_lng: float
    risk_level: str
    risk_score: float
    total_meters: int
    transformer_count: int
    active_alerts: int
    avg_transformer_load_pct: float
    transformers: list[ZoneDetailTransformerOut]
    recent_alerts: list[ZoneAlertSummaryOut]
    forecast_points: list[ZoneForecastSummaryPointOut]

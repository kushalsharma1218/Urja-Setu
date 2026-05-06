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

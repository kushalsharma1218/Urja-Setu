"""Pydantic schemas for Meter and MeterReading."""
import uuid
from datetime import datetime
from pydantic import BaseModel


class MeterOut(BaseModel):
    id: uuid.UUID
    meter_number: str
    consumer_type: str
    tariff_category: str
    sanctioned_load_kw: float
    lat: float
    lng: float
    is_active: bool
    zone_name: str | None = None
    transformer_code: str | None = None
    latest_reading_kwh: float | None = None
    anomaly_score: float | None = None
    has_active_alert: bool = False
    avg_consumption_kwh: float | None = None
    estimated_loss_inr: float | None = None
    active_alert_count: int = 0

    model_config = {"from_attributes": True}


class MeterListResponse(BaseModel):
    meters: list[MeterOut]
    total: int
    page: int
    limit: int


class MeterReadingOut(BaseModel):
    time: datetime
    consumption_kwh: float
    voltage: float | None
    power_factor: float | None
    temperature_c: float | None

    model_config = {"from_attributes": True}


class PeerAvgPoint(BaseModel):
    time: datetime
    avg_kwh: float


class MeterReadingsResponse(BaseModel):
    meter_id: uuid.UUID
    meter_number: str
    readings: list[MeterReadingOut]
    peer_average: list[PeerAvgPoint]

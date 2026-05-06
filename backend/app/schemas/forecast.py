"""Pydantic schemas for ForecastResult."""
import uuid
from datetime import datetime
from pydantic import BaseModel


class ForecastPointOut(BaseModel):
    target_time: datetime
    predicted_kwh: float
    lower_bound: float | None
    upper_bound: float | None
    confidence: float | None
    attention_weights: dict | None = None

    model_config = {"from_attributes": True}


class ActualVsPredicted(BaseModel):
    time: datetime
    predicted: float
    actual: float | None
    error_pct: float | None


class ZoneForecastResponse(BaseModel):
    zone_id: uuid.UUID
    zone_name: str
    forecasts: list[ForecastPointOut]
    actual_vs_predicted: list[ActualVsPredicted]

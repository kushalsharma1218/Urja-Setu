"""Pydantic schemas for AnomalyAlert and InspectionBrief."""
import uuid
from datetime import datetime
from pydantic import BaseModel


class ExplanationFactor(BaseModel):
    model: str
    score: float
    reason: str


class Explanation(BaseModel):
    summary: str
    factors: list[ExplanationFactor]


class AnomalyAlertOut(BaseModel):
    id: uuid.UUID
    meter_id: uuid.UUID
    meter_number: str | None = None
    zone_name: str | None = None
    transformer_code: str | None = None
    detected_at: datetime
    score_isolation_forest: float | None
    score_lstm_ae: float | None
    score_energy_balance: float | None
    composite_score: float
    severity: str
    anomaly_type: str | None
    explanation: dict
    status: str
    inspector_feedback: str | None
    resolved_at: datetime | None
    estimated_loss_rupees: float | None = None

    model_config = {"from_attributes": True}


class AnomalyListResponse(BaseModel):
    alerts: list[AnomalyAlertOut]
    total: int


class AnomalyHistoryPoint(BaseModel):
    time: datetime
    consumption_kwh: float
    peer_average_kwh: float | None = None


class AnomalyDetailOut(AnomalyAlertOut):
    history: list[AnomalyHistoryPoint] = []
    brief_count: int = 0
    revenue_estimate: dict | None = None


class AlertFeedbackIn(BaseModel):
    status: str  # resolved / false_positive / investigating
    inspector_feedback: str | None = None


class BriefData(BaseModel):
    meter_number: str
    address: str
    anomaly_summary: str
    legal_reference: str
    recommended_action: str
    estimated_loss: str
    composite_score: float
    severity: str
    factors: list[dict]
    generated_at: str


class BriefOut(BaseModel):
    brief_id: uuid.UUID
    pdf_url: str
    brief_data: BriefData

"""Pydantic schema for the dashboard summary endpoint."""
from datetime import datetime
from pydantic import BaseModel


class DashboardSummary(BaseModel):
    total_meters: int
    active_meters: int
    active_alerts: int
    critical_alerts: int
    high_alerts: int
    total_zones: int
    zones_at_risk: int
    estimated_loss_lakhs: float
    forecast_accuracy_pct: float
    false_positive_rate_pct: float
    readings_today: int
    last_updated: datetime

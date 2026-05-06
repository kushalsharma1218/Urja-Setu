"""Revenue loss estimation service."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.meter import Meter, MeterReading
from app.models.anomaly import AnomalyAlert

logger = logging.getLogger(__name__)

# BESCOM tariff rates ₹/kWh (simplified)
TARIFF_RATES: dict[str, float] = {
    "BJ_LT1": 4.10,   # Gruha Jyothi / domestic subsidised
    "LT1": 5.75,       # Domestic standard
    "LT2": 7.50,       # Commercial LT
    "LT3": 6.80,       # Industrial LT
    "HT1": 5.80,       # Industrial HT
    "HT2": 6.20,       # Bulk supply
}
DEFAULT_TARIFF = 5.75


class RevenueService:
    """Estimates revenue loss for a given anomaly alert."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def estimate_loss(self, alert_id: UUID) -> dict:
        """
        Revenue Loss = (Expected - Reported) × Tariff × Duration_days
        """
        # Load alert + meter
        alert_result = await self.db.execute(
            select(AnomalyAlert).where(AnomalyAlert.id == alert_id)
        )
        alert = alert_result.scalar_one_or_none()
        if alert is None:
            return {"error": "Alert not found"}

        meter_result = await self.db.execute(
            select(Meter).where(Meter.id == alert.meter_id)
        )
        meter = meter_result.scalar_one_or_none()
        if meter is None:
            return {"error": "Meter not found"}

        tariff = TARIFF_RATES.get(meter.tariff_category, DEFAULT_TARIFF)

        # Peer average consumption (last 30 days, same type + transformer)
        peer_avg = await self._peer_daily_avg(meter)
        actual_avg = await self._actual_daily_avg(meter)

        gap_kwh_day = max(peer_avg - actual_avg, 0.0)

        # Estimate how long the anomaly has been ongoing (max 90 days)
        duration_days = min(
            (datetime.now(timezone.utc) - alert.detected_at).days + 1,
            90
        )

        total_loss = gap_kwh_day * tariff * duration_days

        return {
            "meter_id": str(meter.id),
            "meter_number": meter.meter_number,
            "tariff_category": meter.tariff_category,
            "tariff_rate_per_kwh": tariff,
            "peer_avg_kwh_per_day": round(peer_avg, 2),
            "actual_avg_kwh_per_day": round(actual_avg, 2),
            "gap_kwh_per_day": round(gap_kwh_day, 2),
            "estimated_duration_days": duration_days,
            "total_loss_rupees": round(total_loss, 2),
            "total_loss_lakhs": round(total_loss / 100_000, 4),
        }

    async def _peer_daily_avg(self, meter: Meter) -> float:
        """Mean daily kWh for peer meters (same type + same transformer)."""
        cutoff = datetime.now(timezone.utc) - timedelta(days=30)
        result = await self.db.execute(
            select(func.avg(MeterReading.consumption_kwh) * 96)  # 96 × 15-min = 1 day
            .join(Meter, Meter.id == MeterReading.meter_id)
            .where(
                and_(
                    Meter.transformer_id == meter.transformer_id,
                    Meter.consumer_type == meter.consumer_type,
                    Meter.id != meter.id,
                    MeterReading.reading_time >= cutoff,
                )
            )
        )
        return float(result.scalar() or meter.sanctioned_load_kw * 4)

    async def _actual_daily_avg(self, meter: Meter) -> float:
        """Mean daily kWh for the flagged meter (last 30 days)."""
        cutoff = datetime.now(timezone.utc) - timedelta(days=30)
        result = await self.db.execute(
            select(func.avg(MeterReading.consumption_kwh) * 96)
            .where(
                and_(
                    MeterReading.meter_id == meter.id,
                    MeterReading.reading_time >= cutoff,
                )
            )
        )
        return float(result.scalar() or 0.0)

"""Forecasts API — zone-level demand forecasts."""
from datetime import datetime, timedelta, timezone
from uuid import UUID
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.forecast import ForecastResult
from app.models.zone import Zone
from app.schemas.forecast import ForecastPointOut, ZoneForecastResponse, ActualVsPredicted

router = APIRouter()


@router.get("/zone/{zone_id}", response_model=ZoneForecastResponse)
async def get_zone_forecast(
    zone_id: UUID,
    horizon: str = Query("24h", regex="^(24h|7d)$"),
    db: AsyncSession = Depends(get_db),
):
    """Return demand forecasts for a zone (24h or 7d horizon)."""
    zone_result = await db.execute(select(Zone).where(Zone.id == zone_id))
    zone = zone_result.scalar_one_or_none()
    if not zone:
        raise HTTPException(404, "Zone not found")

    now = datetime.now(timezone.utc)
    horizon_hours = 24 if horizon == "24h" else 168

    # Future forecasts
    future_result = await db.execute(
        select(ForecastResult)
        .where(and_(
            ForecastResult.zone_id == zone_id,
            ForecastResult.target_time >= now,
            ForecastResult.target_time <= now + timedelta(hours=horizon_hours),
        ))
        .order_by(ForecastResult.target_time)
    )
    future = future_result.scalars().all()

    # Past actual vs predicted (last 48h)
    past_result = await db.execute(
        select(ForecastResult)
        .where(and_(
            ForecastResult.zone_id == zone_id,
            ForecastResult.target_time >= now - timedelta(hours=48),
            ForecastResult.target_time < now,
            ForecastResult.actual_kwh.isnot(None),
        ))
        .order_by(ForecastResult.target_time)
    )
    past = past_result.scalars().all()

    avp = []
    for p in past:
        if p.actual_kwh is not None:
            error = abs(p.predicted_kwh - p.actual_kwh) / (abs(p.actual_kwh) + 1) * 100
            avp.append(ActualVsPredicted(
                time=p.target_time,
                predicted=p.predicted_kwh,
                actual=p.actual_kwh,
                error_pct=round(error, 2),
            ))

    return ZoneForecastResponse(
        zone_id=zone_id,
        zone_name=zone.name,
        forecasts=[
            ForecastPointOut(
                target_time=f.target_time,
                predicted_kwh=f.predicted_kwh,
                lower_bound=f.lower_bound,
                upper_bound=f.upper_bound,
                confidence=f.confidence,
                attention_weights=f.attention_weights,
            )
            for f in future
        ],
        actual_vs_predicted=avp,
    )


@router.get("/zones/all/latest")
async def get_all_zones_latest_forecast(db: AsyncSession = Depends(get_db)):
    """Return latest forecast snapshot for all zones (for dashboard chart)."""
    now = datetime.now(timezone.utc)
    zones_result = await db.execute(select(Zone))
    zones = zones_result.scalars().all()

    result = []
    for zone in zones:
        forecast = (await db.execute(
            select(ForecastResult)
            .where(and_(
                ForecastResult.zone_id == zone.id,
                ForecastResult.target_time >= now,
            ))
            .order_by(ForecastResult.target_time)
            .limit(24)
        )).scalars().all()

        result.append({
            "zone_id": str(zone.id),
            "zone_name": zone.name,
            "points": [
                {
                    "time": f.target_time.isoformat(),
                    "predicted_kwh": f.predicted_kwh,
                    "lower_bound": f.lower_bound,
                    "upper_bound": f.upper_bound,
                }
                for f in forecast
            ],
        })

    return result

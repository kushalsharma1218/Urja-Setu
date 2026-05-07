"""Zones API — zone list and zone detail."""
from datetime import datetime, timedelta, timezone
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.zone import Zone, Transformer
from app.models.meter import Meter
from app.models.anomaly import AnomalyAlert
from app.models.forecast import ForecastResult
from app.schemas.zone import ZoneOut, ZoneDetailOut, ZoneDetailTransformerOut, ZoneAlertSummaryOut, ZoneForecastSummaryPointOut

router = APIRouter()


@router.get("", response_model=list[ZoneOut])
async def list_zones(db: AsyncSession = Depends(get_db)):
    """Return all zones ordered by risk score descending."""
    result = await db.execute(select(Zone).order_by(Zone.risk_score.desc()))
    return result.scalars().all()


@router.get("/{zone_id}", response_model=ZoneDetailOut)
async def get_zone(zone_id: UUID, db: AsyncSession = Depends(get_db)):
    """Return detailed zone info including transformers and alert counts."""
    result = await db.execute(select(Zone).where(Zone.id == zone_id))
    zone = result.scalar_one_or_none()
    if not zone:
        raise HTTPException(404, "Zone not found")

    transformers_result = await db.execute(
        select(Transformer).where(Transformer.zone_id == zone_id)
    )
    transformers = transformers_result.scalars().all()

    total_meters = (await db.execute(
        select(func.count(Meter.id))
        .join(Transformer, Transformer.id == Meter.transformer_id)
        .where(Transformer.zone_id == zone_id)
    )).scalar() or 0

    active_alerts = (await db.execute(
        select(func.count(AnomalyAlert.id))
        .join(Meter, Meter.id == AnomalyAlert.meter_id)
        .join(Transformer, Transformer.id == Meter.transformer_id)
        .where(and_(
            Transformer.zone_id == zone_id,
            AnomalyAlert.status == "open",
        ))
    )).scalar() or 0

    avg_transformer_load = (await db.execute(
        select(func.avg(Transformer.current_load_pct)).where(Transformer.zone_id == zone_id)
    )).scalar() or 0.0

    transformer_items: list[ZoneDetailTransformerOut] = []
    for t in transformers:
        meter_count = (await db.execute(
            select(func.count(Meter.id)).where(Meter.transformer_id == t.id)
        )).scalar() or 0
        transformer_alerts = (await db.execute(
            select(func.count(AnomalyAlert.id))
            .join(Meter, Meter.id == AnomalyAlert.meter_id)
            .where(and_(Meter.transformer_id == t.id, AnomalyAlert.status == "open"))
        )).scalar() or 0
        transformer_items.append(
            ZoneDetailTransformerOut(
                id=t.id,
                code=t.code,
                capacity_kva=t.capacity_kva,
                lat=t.lat,
                lng=t.lng,
                current_load_pct=t.current_load_pct,
                meter_count=meter_count,
                active_alerts=transformer_alerts,
            )
        )

    recent_alert_rows = (await db.execute(
        select(AnomalyAlert, Meter, Transformer)
        .join(Meter, Meter.id == AnomalyAlert.meter_id)
        .join(Transformer, Transformer.id == Meter.transformer_id)
        .where(Transformer.zone_id == zone_id)
        .order_by(AnomalyAlert.detected_at.desc())
        .limit(10)
    )).all()

    recent_alerts = [
        ZoneAlertSummaryOut(
            id=alert.id,
            meter_id=meter.id,
            meter_number=meter.meter_number,
            anomaly_type=alert.anomaly_type,
            severity=alert.severity,
            status=alert.status,
            composite_score=alert.composite_score,
            detected_at=alert.detected_at,
            transformer_code=transformer.code,
        )
        for alert, meter, transformer in recent_alert_rows
    ]

    now = datetime.now(timezone.utc)
    forecast_rows = (await db.execute(
        select(ForecastResult)
        .where(and_(
            ForecastResult.zone_id == zone_id,
            ForecastResult.target_time >= now - timedelta(hours=24),
            ForecastResult.target_time <= now + timedelta(hours=24),
        ))
        .order_by(ForecastResult.target_time)
    )).scalars().all()

    forecast_points = [
        ZoneForecastSummaryPointOut(
            target_time=row.target_time,
            predicted_kwh=row.predicted_kwh,
            actual_kwh=row.actual_kwh,
            lower_bound=row.lower_bound,
            upper_bound=row.upper_bound,
        )
        for row in forecast_rows
    ]

    return ZoneDetailOut(
        id=zone.id,
        name=zone.name,
        code=zone.code,
        center_lat=zone.center_lat,
        center_lng=zone.center_lng,
        risk_level=zone.risk_level,
        risk_score=zone.risk_score,
        total_meters=total_meters,
        transformer_count=len(transformers),
        active_alerts=active_alerts,
        avg_transformer_load_pct=round(float(avg_transformer_load), 1),
        transformers=transformer_items,
        recent_alerts=recent_alerts,
        forecast_points=forecast_points,
    )

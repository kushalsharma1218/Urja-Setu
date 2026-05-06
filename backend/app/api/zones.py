"""Zones API — zone list and zone detail."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.zone import Zone, Transformer
from app.models.meter import Meter
from app.models.anomaly import AnomalyAlert
from app.schemas.zone import ZoneOut, TransformerOut

router = APIRouter()


@router.get("", response_model=list[ZoneOut])
async def list_zones(db: AsyncSession = Depends(get_db)):
    """Return all zones ordered by risk score descending."""
    result = await db.execute(select(Zone).order_by(Zone.risk_score.desc()))
    return result.scalars().all()


@router.get("/{zone_id}")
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

    return {
        "id": str(zone.id),
        "name": zone.name,
        "code": zone.code,
        "center_lat": zone.center_lat,
        "center_lng": zone.center_lng,
        "risk_level": zone.risk_level,
        "risk_score": zone.risk_score,
        "total_meters": total_meters,
        "active_alerts": active_alerts,
        "transformers": [
            {
                "id": str(t.id),
                "code": t.code,
                "capacity_kva": t.capacity_kva,
                "lat": t.lat,
                "lng": t.lng,
                "current_load_pct": t.current_load_pct,
            }
            for t in transformers
        ],
    }

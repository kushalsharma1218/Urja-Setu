"""Meters API — list meters, get readings, peer comparison."""
from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.meter import Meter, MeterReading
from app.models.anomaly import AnomalyAlert
from app.models.zone import Transformer, Zone
from app.schemas.meter import (
    MeterOut, MeterListResponse, MeterReadingOut,
    PeerAvgPoint, MeterReadingsResponse
)

router = APIRouter()


@router.get("", response_model=MeterListResponse)
async def list_meters(
    zone_id: Optional[UUID] = None,
    status: Optional[str] = None,   # "active" | "flagged"
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """List meters with optional filters. Returns paginated results."""
    query = select(Meter)

    if zone_id:
        query = query.join(Transformer, Transformer.id == Meter.transformer_id).where(
            Transformer.zone_id == zone_id
        )

    if status == "flagged":
        flagged_ids = select(AnomalyAlert.meter_id).where(AnomalyAlert.status == "open").distinct()
        query = query.where(Meter.id.in_(flagged_ids))
    elif status == "active":
        query = query.where(Meter.is_active == True)

    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar() or 0
    result = await db.execute(query.offset((page - 1) * limit).limit(limit))
    meters = result.scalars().all()

    items: list[MeterOut] = []
    for m in meters:
        # Get transformer + zone names
        t_result = await db.execute(select(Transformer).where(Transformer.id == m.transformer_id))
        transformer = t_result.scalar_one_or_none()
        zone_name = None
        if transformer:
            z_result = await db.execute(select(Zone).where(Zone.id == transformer.zone_id))
            zone = z_result.scalar_one_or_none()
            zone_name = zone.name if zone else None

        # Latest reading
        latest = (await db.execute(
            select(MeterReading.consumption_kwh)
            .where(MeterReading.meter_id == m.id)
            .order_by(desc(MeterReading.reading_time))
            .limit(1)
        )).scalar()

        # Active alert score
        alert = (await db.execute(
            select(AnomalyAlert.composite_score)
            .where(and_(AnomalyAlert.meter_id == m.id, AnomalyAlert.status == "open"))
            .order_by(desc(AnomalyAlert.composite_score))
            .limit(1)
        )).scalar()

        items.append(MeterOut(
            id=m.id,
            meter_number=m.meter_number,
            consumer_type=m.consumer_type,
            tariff_category=m.tariff_category,
            sanctioned_load_kw=m.sanctioned_load_kw,
            lat=m.lat,
            lng=m.lng,
            is_active=m.is_active,
            zone_name=zone_name,
            transformer_code=transformer.code if transformer else None,
            latest_reading_kwh=float(latest) if latest else None,
            anomaly_score=float(alert) if alert else None,
            has_active_alert=alert is not None,
        ))

    return MeterListResponse(meters=items, total=total, page=page, limit=limit)


@router.get("/{meter_id}", response_model=MeterOut)
async def get_meter(
    meter_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Return single meter detail with zone name, transformer code, latest alert info."""
    from fastapi import HTTPException
    meter_result = await db.execute(select(Meter).where(Meter.id == meter_id))
    meter = meter_result.scalar_one_or_none()
    if not meter:
        raise HTTPException(404, "Meter not found")

    transformer = (await db.execute(
        select(Transformer).where(Transformer.id == meter.transformer_id)
    )).scalar_one_or_none()
    zone_name = None
    if transformer:
        z = (await db.execute(select(Zone).where(Zone.id == transformer.zone_id))).scalar_one_or_none()
        zone_name = z.name if z else None

    latest = (await db.execute(
        select(MeterReading.consumption_kwh)
        .where(MeterReading.meter_id == meter_id)
        .order_by(desc(MeterReading.reading_time))
        .limit(1)
    )).scalar()

    alert = (await db.execute(
        select(AnomalyAlert.composite_score)
        .where(and_(AnomalyAlert.meter_id == meter_id, AnomalyAlert.status == "open"))
        .order_by(desc(AnomalyAlert.composite_score))
        .limit(1)
    )).scalar()

    return MeterOut(
        id=meter.id,
        meter_number=meter.meter_number,
        consumer_type=meter.consumer_type,
        tariff_category=meter.tariff_category,
        sanctioned_load_kw=meter.sanctioned_load_kw,
        lat=meter.lat,
        lng=meter.lng,
        is_active=meter.is_active,
        zone_name=zone_name,
        transformer_code=transformer.code if transformer else None,
        latest_reading_kwh=float(latest) if latest else None,
        anomaly_score=float(alert) if alert else None,
        has_active_alert=alert is not None,
    )


@router.get("/{meter_id}/readings", response_model=MeterReadingsResponse)
async def get_meter_readings(
    meter_id: UUID,
    start: Optional[datetime] = None,
    end: Optional[datetime] = None,
    interval: str = Query("15min", regex="^(15min|1hr|1day)$"),
    db: AsyncSession = Depends(get_db),
):
    """Get time-series readings for a meter with peer comparison."""
    if not end:
        end = datetime.now(timezone.utc)
    if not start:
        start = end - timedelta(days=7)

    meter_result = await db.execute(select(Meter).where(Meter.id == meter_id))
    meter = meter_result.scalar_one_or_none()
    if not meter:
        from fastapi import HTTPException
        raise HTTPException(404, "Meter not found")

    readings_result = await db.execute(
        select(MeterReading)
        .where(and_(
            MeterReading.meter_id == meter_id,
            MeterReading.reading_time >= start,
            MeterReading.reading_time <= end,
        ))
        .order_by(MeterReading.reading_time)
        .limit(2000)
    )
    readings = readings_result.scalars().all()

    # Peer average (same consumer type + transformer)
    peer_result = await db.execute(
        select(MeterReading.reading_time, func.avg(MeterReading.consumption_kwh))
        .join(Meter, Meter.id == MeterReading.meter_id)
        .where(and_(
            Meter.transformer_id == meter.transformer_id,
            Meter.consumer_type == meter.consumer_type,
            Meter.id != meter_id,
            MeterReading.reading_time >= start,
            MeterReading.reading_time <= end,
        ))
        .group_by(MeterReading.reading_time)
        .order_by(MeterReading.reading_time)
        .limit(2000)
    )
    peer_rows = peer_result.all()

    return MeterReadingsResponse(
        meter_id=meter_id,
        meter_number=meter.meter_number,
        readings=[
            MeterReadingOut(
                time=r.reading_time,
                consumption_kwh=r.consumption_kwh,
                voltage=r.voltage,
                power_factor=r.power_factor,
                temperature_c=r.temperature_c,
            )
            for r in readings
        ],
        peer_average=[
            PeerAvgPoint(time=row[0], avg_kwh=float(row[1]))
            for row in peer_rows
        ],
    )

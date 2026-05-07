"""Anomalies API — list, filter, update feedback, generate briefs."""
from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy import select, func, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.anomaly import AnomalyAlert, InspectionBrief
from app.models.meter import Meter, MeterReading
from app.models.zone import Transformer, Zone
from app.schemas.anomaly import (
    AnomalyAlertOut, AnomalyListResponse, AlertFeedbackIn, BriefOut, BriefData,
    AnomalyDetailOut, AnomalyHistoryPoint,
)
from app.services.revenue_service import RevenueService
from app.services.brief_service import BriefService

router = APIRouter()
briefs_router = APIRouter()


async def _build_alert_out(db: AsyncSession, alert: AnomalyAlert) -> AnomalyAlertOut:
    meter = (await db.execute(select(Meter).where(Meter.id == alert.meter_id))).scalar_one_or_none()
    transformer = None
    zone_name = None
    if meter:
        transformer = (await db.execute(
            select(Transformer).where(Transformer.id == meter.transformer_id)
        )).scalar_one_or_none()
        if transformer:
            zone = (await db.execute(
                select(Zone).where(Zone.id == transformer.zone_id)
            )).scalar_one_or_none()
            zone_name = zone.name if zone else None

    revenue = await RevenueService(db).estimate_loss(alert.id)
    loss = revenue.get("total_loss_rupees")

    return AnomalyAlertOut(
        id=alert.id,
        meter_id=alert.meter_id,
        meter_number=meter.meter_number if meter else None,
        zone_name=zone_name,
        transformer_code=transformer.code if transformer else None,
        detected_at=alert.detected_at,
        score_isolation_forest=alert.score_isolation_forest,
        score_lstm_ae=alert.score_lstm_ae,
        score_energy_balance=alert.score_energy_balance,
        composite_score=alert.composite_score,
        severity=alert.severity,
        anomaly_type=alert.anomaly_type,
        explanation=alert.explanation,
        status=alert.status,
        inspector_feedback=alert.inspector_feedback,
        resolved_at=alert.resolved_at,
        estimated_loss_rupees=loss,
    )


@router.get("", response_model=AnomalyListResponse)
async def list_anomalies(
    severity: Optional[str] = None,
    status: Optional[str] = "open",
    zone_id: Optional[UUID] = None,
    meter_id: Optional[UUID] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """List anomaly alerts with optional filters, ordered by composite score desc."""
    query = select(AnomalyAlert)

    filters = []
    if severity:
        filters.append(AnomalyAlert.severity == severity)
    if status:
        filters.append(AnomalyAlert.status == status)
    if meter_id:
        filters.append(AnomalyAlert.meter_id == meter_id)
    if zone_id:
        query = query.join(Meter, Meter.id == AnomalyAlert.meter_id)\
                     .join(Transformer, Transformer.id == Meter.transformer_id)\
                     .where(Transformer.zone_id == zone_id)
    if filters:
        query = query.where(and_(*filters))

    query = query.order_by(desc(AnomalyAlert.composite_score))

    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar() or 0
    result = await db.execute(query.offset((page - 1) * limit).limit(limit))
    alerts = result.scalars().all()

    items = [await _build_alert_out(db, alert) for alert in alerts]

    return AnomalyListResponse(alerts=items, total=total)


@router.get("/{alert_id}", response_model=AnomalyDetailOut)
async def get_anomaly_detail(
    alert_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Return full alert detail including local meter history and peer comparison."""
    result = await db.execute(select(AnomalyAlert).where(AnomalyAlert.id == alert_id))
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(404, "Alert not found")

    base = await _build_alert_out(db, alert)
    meter = (await db.execute(select(Meter).where(Meter.id == alert.meter_id))).scalar_one_or_none()
    if meter is None:
        return AnomalyDetailOut(**base.model_dump(), history=[], brief_count=0, revenue_estimate=None)

    start = alert.detected_at - timedelta(hours=24)
    end = alert.detected_at + timedelta(hours=24)

    readings = (await db.execute(
        select(MeterReading)
        .where(and_(
            MeterReading.meter_id == meter.id,
            MeterReading.reading_time >= start,
            MeterReading.reading_time <= end,
        ))
        .order_by(MeterReading.reading_time)
    )).scalars().all()

    peer_rows = (await db.execute(
        select(MeterReading.reading_time, func.avg(MeterReading.consumption_kwh))
        .join(Meter, Meter.id == MeterReading.meter_id)
        .where(and_(
            Meter.transformer_id == meter.transformer_id,
            Meter.consumer_type == meter.consumer_type,
            Meter.id != meter.id,
            MeterReading.reading_time >= start,
            MeterReading.reading_time <= end,
        ))
        .group_by(MeterReading.reading_time)
        .order_by(MeterReading.reading_time)
    )).all()
    peer_map = {row[0]: float(row[1]) for row in peer_rows}

    brief_count = (await db.execute(
        select(func.count(InspectionBrief.id)).where(InspectionBrief.alert_id == alert_id)
    )).scalar() or 0

    revenue = await RevenueService(db).estimate_loss(alert.id)

    return AnomalyDetailOut(
        **base.model_dump(),
        history=[
            AnomalyHistoryPoint(
                time=reading.reading_time,
                consumption_kwh=reading.consumption_kwh,
                peer_average_kwh=peer_map.get(reading.reading_time),
            )
            for reading in readings
        ],
        brief_count=int(brief_count),
        revenue_estimate=revenue if "error" not in revenue else None,
    )


@router.patch("/{alert_id}/feedback")
async def update_feedback(
    alert_id: UUID,
    body: AlertFeedbackIn,
    db: AsyncSession = Depends(get_db),
):
    """Update alert status and inspector feedback (human-in-the-loop)."""
    result = await db.execute(select(AnomalyAlert).where(AnomalyAlert.id == alert_id))
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(404, "Alert not found")

    alert.status = body.status
    alert.inspector_feedback = body.inspector_feedback
    if body.status in ("resolved", "false_positive"):
        alert.resolved_at = datetime.now(timezone.utc)

    await db.commit()
    return {"message": "Alert updated", "id": str(alert_id)}


@router.post("/{alert_id}/generate-brief", response_model=BriefOut)
async def generate_brief(
    alert_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Auto-generate an inspection brief (and PDF) for the given alert."""
    svc = BriefService(db)
    brief = await svc.generate_brief(alert_id)
    await db.commit()

    data = brief.brief_data
    return BriefOut(
        brief_id=brief.id,
        pdf_url=f"/api/briefs/{brief.id}/download",
        brief_data=BriefData(
            meter_number=data.get("meter_number", ""),
            address=data.get("address", ""),
            anomaly_summary=data.get("anomaly_summary", ""),
            legal_reference=data.get("legal_reference", ""),
            recommended_action=data.get("recommended_action", ""),
            estimated_loss=data.get("estimated_loss", ""),
            composite_score=data.get("composite_score", 0.0),
            severity=data.get("severity", ""),
            factors=data.get("factors", []),
            generated_at=data.get("generated_at", ""),
        ),
    )


@router.get("/briefs/{brief_id}/download")
@briefs_router.get("/{brief_id}/download")
async def download_brief(brief_id: UUID, db: AsyncSession = Depends(get_db)):
    """Download the PDF inspection brief."""
    result = await db.execute(select(InspectionBrief).where(InspectionBrief.id == brief_id))
    brief = result.scalar_one_or_none()
    if not brief or not brief.pdf_path:
        raise HTTPException(404, "Brief PDF not found")
    return FileResponse(brief.pdf_path, media_type="application/pdf",
                        filename=f"inspection_brief_{brief_id}.pdf")

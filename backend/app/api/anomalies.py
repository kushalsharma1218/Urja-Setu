"""Anomalies API — list, filter, update feedback, generate briefs."""
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy import select, func, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.anomaly import AnomalyAlert, InspectionBrief
from app.models.meter import Meter
from app.models.zone import Transformer, Zone
from app.schemas.anomaly import (
    AnomalyAlertOut, AnomalyListResponse, AlertFeedbackIn, BriefOut, BriefData
)
from app.services.revenue_service import RevenueService
from app.services.brief_service import BriefService

router = APIRouter()


@router.get("", response_model=AnomalyListResponse)
async def list_anomalies(
    severity: Optional[str] = None,
    status: Optional[str] = "open",
    zone_id: Optional[UUID] = None,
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

    items: list[AnomalyAlertOut] = []
    for alert in alerts:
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

        # Estimate loss
        rev_svc = RevenueService(db)
        revenue = await rev_svc.estimate_loss(alert.id)
        loss = revenue.get("total_loss_rupees")

        items.append(AnomalyAlertOut(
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
        ))

    return AnomalyListResponse(alerts=items, total=total)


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
async def download_brief(brief_id: UUID, db: AsyncSession = Depends(get_db)):
    """Download the PDF inspection brief."""
    result = await db.execute(select(InspectionBrief).where(InspectionBrief.id == brief_id))
    brief = result.scalar_one_or_none()
    if not brief or not brief.pdf_path:
        raise HTTPException(404, "Brief PDF not found")
    return FileResponse(brief.pdf_path, media_type="application/pdf",
                        filename=f"inspection_brief_{brief_id}.pdf")

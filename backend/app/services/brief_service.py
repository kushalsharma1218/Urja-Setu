"""Inspection brief generator — creates structured briefs and PDF files."""
from __future__ import annotations

import logging
import os
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.anomaly import AnomalyAlert, InspectionBrief
from app.models.meter import Meter
from app.models.zone import Transformer, Zone
from app.services.revenue_service import RevenueService

logger = logging.getLogger(__name__)

BRIEF_DIR = "/tmp/urjasetu_briefs"


class BriefService:
    """Generates inspection briefs for anomaly alerts."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.revenue_svc = RevenueService(db)
        os.makedirs(BRIEF_DIR, exist_ok=True)

    async def generate_brief(self, alert_id: UUID) -> InspectionBrief:
        """Create and persist an InspectionBrief for the given alert."""
        # Load alert
        alert_result = await self.db.execute(
            select(AnomalyAlert).where(AnomalyAlert.id == alert_id)
        )
        alert = alert_result.scalar_one_or_none()
        if alert is None:
            raise ValueError(f"Alert {alert_id} not found")

        # Load meter → transformer → zone
        meter_result = await self.db.execute(select(Meter).where(Meter.id == alert.meter_id))
        meter = meter_result.scalar_one_or_none()

        transformer_result = await self.db.execute(
            select(Transformer).where(Transformer.id == meter.transformer_id)
        )
        transformer = transformer_result.scalar_one_or_none()

        zone_result = await self.db.execute(
            select(Zone).where(Zone.id == transformer.zone_id)
        ) if transformer else None
        zone = zone_result.scalar_one_or_none() if zone_result else None

        # Revenue estimate
        revenue = await self.revenue_svc.estimate_loss(alert_id)

        loss_str = (
            f"₹{revenue['total_loss_rupees']:,.0f} "
            f"({revenue['estimated_duration_days']} days × "
            f"₹{revenue['tariff_rate_per_kwh']}/kWh × "
            f"{revenue['gap_kwh_per_day']:.1f} kWh/day gap)"
        ) if "total_loss_rupees" in revenue else "Unable to estimate"

        brief_data = {
            "meter_number": meter.meter_number if meter else "Unknown",
            "consumer_type": meter.consumer_type if meter else "Unknown",
            "tariff_category": meter.tariff_category if meter else "Unknown",
            "address": (
                f"Zone: {zone.name if zone else 'Unknown'}, "
                f"Transformer: {transformer.code if transformer else 'Unknown'}"
            ),
            "anomaly_summary": alert.explanation.get("summary", "Anomaly detected."),
            "composite_score": alert.composite_score,
            "severity": alert.severity,
            "anomaly_type": alert.anomaly_type or "suspicious",
            "factors": alert.explanation.get("factors", []),
            "estimated_loss": loss_str,
            "legal_reference": "Section 135, Electricity Act 2003 — Theft of Electricity",
            "recommended_action": (
                "1. Physical inspection of meter seal integrity.\n"
                "2. Check for bypass wiring before/after meter.\n"
                "3. Verify consumer load against sanctioned capacity.\n"
                "4. If confirmed, file FIR and issue demand notice."
            ),
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "generated_by": "Urja-Setu AI Platform v1.0",
        }

        # Try to generate PDF
        pdf_path = await self._generate_pdf(brief_data, alert_id)

        brief = InspectionBrief(
            alert_id=alert_id,
            brief_data=brief_data,
            pdf_path=pdf_path,
            status="generated",
        )
        self.db.add(brief)
        await self.db.flush()
        return brief

    async def _generate_pdf(self, data: dict, alert_id: UUID) -> str | None:
        """Generate a PDF inspection brief using ReportLab."""
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import cm
            from reportlab.lib import colors
            from reportlab.platypus import (
                SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
            )

            pdf_path = os.path.join(BRIEF_DIR, f"brief_{alert_id}.pdf")
            doc = SimpleDocTemplate(pdf_path, pagesize=A4,
                                    rightMargin=2*cm, leftMargin=2*cm,
                                    topMargin=2*cm, bottomMargin=2*cm)

            styles = getSampleStyleSheet()
            title_style = ParagraphStyle("title", parent=styles["Heading1"],
                                         fontSize=18, textColor=colors.HexColor("#0a0f1e"),
                                         spaceAfter=6)
            body_style = ParagraphStyle("body", parent=styles["Normal"],
                                        fontSize=10, leading=14)
            label_style = ParagraphStyle("label", parent=styles["Normal"],
                                         fontSize=9, textColor=colors.grey)

            story = []

            # Header
            story.append(Paragraph("⚡ URJA-SETU INSPECTION BRIEF", title_style))
            story.append(Paragraph("Smart Meter Intelligence & Loss Detection — BESCOM", label_style))
            story.append(HRFlowable(width="100%", thickness=2,
                                    color=colors.HexColor("#06b6d4"), spaceAfter=12))

            # Meter details table
            meter_table_data = [
                ["Field", "Value"],
                ["Meter Number", data.get("meter_number", "N/A")],
                ["Consumer Type", data.get("consumer_type", "N/A").capitalize()],
                ["Tariff Category", data.get("tariff_category", "N/A")],
                ["Location", data.get("address", "N/A")],
                ["Severity", data.get("severity", "N/A").upper()],
                ["Anomaly Type", data.get("anomaly_type", "N/A").replace("_", " ").title()],
                ["Composite Score", f"{data.get('composite_score', 0):.2f} / 1.00"],
                ["Estimated Loss", data.get("estimated_loss", "N/A")],
            ]
            t = Table(meter_table_data, colWidths=[5*cm, 11*cm])
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0a0f1e")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1),
                 [colors.HexColor("#f8fafc"), colors.white]),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]))
            story.append(t)
            story.append(Spacer(1, 0.4*cm))

            # Anomaly summary
            story.append(Paragraph("Anomaly Summary", styles["Heading2"]))
            story.append(Paragraph(data.get("anomaly_summary", ""), body_style))
            story.append(Spacer(1, 0.3*cm))

            # Evidence from models
            story.append(Paragraph("Evidence (Model Scores)", styles["Heading2"]))
            for factor in data.get("factors", []):
                model_name = factor.get("model", "").replace("_", " ").title()
                score = factor.get("score", 0)
                reason = factor.get("reason", "")
                story.append(Paragraph(
                    f"<b>{model_name}</b> — Score: {score:.3f}<br/>{reason}",
                    body_style
                ))
                story.append(Spacer(1, 0.2*cm))

            # Legal reference
            story.append(Paragraph("Legal Reference", styles["Heading2"]))
            story.append(Paragraph(data.get("legal_reference", ""), body_style))
            story.append(Spacer(1, 0.3*cm))

            # Recommended action
            story.append(Paragraph("Recommended Action", styles["Heading2"]))
            story.append(Paragraph(
                data.get("recommended_action", "").replace("\n", "<br/>"),
                body_style
            ))
            story.append(Spacer(1, 0.5*cm))
            story.append(HRFlowable(width="100%", thickness=1,
                                    color=colors.HexColor("#e2e8f0")))
            story.append(Paragraph(
                f"Generated by Urja-Setu AI Platform | {data.get('generated_at', '')}",
                label_style
            ))

            doc.build(story)
            return pdf_path

        except Exception as exc:
            logger.warning("PDF generation failed: %s", exc)
            return None

"""SQLAlchemy ORM models for AnomalyAlert and InspectionBrief."""
import uuid
from datetime import datetime
from sqlalchemy import String, Float, Text, DateTime, func, Index, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.database import Base


class AnomalyAlert(Base):
    """An anomaly detected by the ensemble scoring system."""

    __tablename__ = "anomaly_alerts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    meter_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("meters.id"), nullable=False)
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    score_isolation_forest: Mapped[float | None] = mapped_column(Float, nullable=True)
    score_lstm_ae: Mapped[float | None] = mapped_column(Float, nullable=True)
    score_energy_balance: Mapped[float | None] = mapped_column(Float, nullable=True)
    composite_score: Mapped[float] = mapped_column(Float, nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)  # critical/high/medium/low
    anomaly_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    explanation: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(20), default="open")  # open/investigating/resolved/false_positive
    inspector_feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    meter: Mapped["Meter"] = relationship("Meter", back_populates="alerts")
    inspection_briefs: Mapped[list["InspectionBrief"]] = relationship(
        "InspectionBrief", back_populates="alert", lazy="select"
    )

    __table_args__ = (
        Index("idx_alerts_status_score", "status", "composite_score"),
    )


class InspectionBrief(Base):
    """An auto-generated inspection brief for a flagged anomaly."""

    __tablename__ = "inspection_briefs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    alert_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("anomaly_alerts.id"), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    brief_data: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    pdf_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="generated")  # generated/sent/completed

    # Relationship
    alert: Mapped["AnomalyAlert"] = relationship("AnomalyAlert", back_populates="inspection_briefs")

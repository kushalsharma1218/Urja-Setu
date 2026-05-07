"""SQLAlchemy ORM model for ForecastResult."""
import uuid
from datetime import datetime
from sqlalchemy import Float, DateTime, func, Index, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.database import Base


class ForecastResult(Base):
    """A TFT-generated zone-level demand forecast point."""

    __tablename__ = "forecast_results"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    zone_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("zones.id"), nullable=False)
    forecast_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )  # When prediction was made
    target_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )  # What time it predicts
    predicted_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    actual_kwh: Mapped[float | None] = mapped_column(Float, nullable=True)
    lower_bound: Mapped[float | None] = mapped_column(Float, nullable=True)
    upper_bound: Mapped[float | None] = mapped_column(Float, nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    attention_weights: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # Relationship
    zone: Mapped["Zone"] = relationship("Zone", back_populates="forecasts")

    __table_args__ = (
        Index("idx_forecast_zone_target", "zone_id", "target_time"),
    )

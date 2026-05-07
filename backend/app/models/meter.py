"""SQLAlchemy ORM models for Meter and MeterReading."""
import uuid
from datetime import datetime
from sqlalchemy import String, Float, Boolean, DateTime, BigInteger, func, Index, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base


class Meter(Base):
    """A smart electricity meter installed at a consumer premises."""

    __tablename__ = "meters"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    transformer_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("transformers.id"), nullable=False)
    meter_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    consumer_type: Mapped[str] = mapped_column(String(30), nullable=False)  # domestic/commercial/industrial
    tariff_category: Mapped[str] = mapped_column(String(30), nullable=False)  # BJ_LT1/LT2/HT1
    sanctioned_load_kw: Mapped[float] = mapped_column(Float, nullable=False)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lng: Mapped[float] = mapped_column(Float, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    installed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    transformer: Mapped["Transformer"] = relationship("Transformer", back_populates="meters")
    readings: Mapped[list["MeterReading"]] = relationship(
        "MeterReading", back_populates="meter", lazy="select"
    )
    alerts: Mapped[list["AnomalyAlert"]] = relationship(
        "AnomalyAlert", back_populates="meter", lazy="select"
    )


class MeterReading(Base):
    """A single 15-minute interval reading from a smart meter."""

    __tablename__ = "meter_readings"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    meter_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("meters.id"), nullable=False)
    reading_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    consumption_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    voltage: Mapped[float | None] = mapped_column(Float, nullable=True)
    current_amp: Mapped[float | None] = mapped_column(Float, nullable=True)
    power_factor: Mapped[float | None] = mapped_column(Float, nullable=True)
    temperature_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(String(20), default="synthetic")

    # Relationship
    meter: Mapped["Meter"] = relationship("Meter", back_populates="readings")

    __table_args__ = (
        Index("idx_readings_meter_time", "meter_id", "reading_time"),
        Index("idx_readings_time", "reading_time"),
    )

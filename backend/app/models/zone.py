"""SQLAlchemy ORM models for Zone and Transformer."""
import uuid
from datetime import datetime
from sqlalchemy import String, Float, Text, DateTime, func, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.database import Base


class Zone(Base):
    """A geographic zone in Bengaluru (e.g., Koramangala, HSR Layout)."""

    __tablename__ = "zones"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    center_lat: Mapped[float] = mapped_column(Float, nullable=False)
    center_lng: Mapped[float] = mapped_column(Float, nullable=False)
    boundary_geojson: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    risk_level: Mapped[str] = mapped_column(String(20), default="normal")  # normal/watch/critical
    risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    transformers: Mapped[list["Transformer"]] = relationship(
        "Transformer", back_populates="zone", lazy="select"
    )
    forecasts: Mapped[list["ForecastResult"]] = relationship(
        "ForecastResult", back_populates="zone", lazy="select"
    )


class Transformer(Base):
    """A distribution transformer feeding a group of meters."""

    __tablename__ = "transformers"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    zone_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("zones.id"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    capacity_kva: Mapped[float] = mapped_column(Float, nullable=False)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lng: Mapped[float] = mapped_column(Float, nullable=False)
    current_load_pct: Mapped[float] = mapped_column(Float, default=0.0)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    zone: Mapped["Zone"] = relationship("Zone", back_populates="transformers")
    meters: Mapped[list["Meter"]] = relationship(
        "Meter", back_populates="transformer", lazy="select"
    )

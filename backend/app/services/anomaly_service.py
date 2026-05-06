"""Anomaly detection service — orchestrates the 3-model ensemble pipeline."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from uuid import UUID

import numpy as np
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.meter import Meter, MeterReading
from app.models.zone import Transformer
from app.models.anomaly import AnomalyAlert
from app.ml.isolation_forest import IsolationForestModel
from app.ml.lstm_autoencoder import LSTMAEModel
from app.ml.ensemble import EnsembleScorer

logger = logging.getLogger(__name__)


class AnomalyService:
    """Runs the full ensemble detection pipeline for a given meter."""

    def __init__(
        self,
        if_model: IsolationForestModel,
        lstm_model: LSTMAEModel,
        scorer: EnsembleScorer,
        db: AsyncSession,
    ):
        self.if_model = if_model
        self.lstm_model = lstm_model
        self.scorer = scorer
        self.db = db

    async def run_detection(self, meter_id: UUID) -> AnomalyAlert | None:
        """Run full pipeline and persist an AnomalyAlert if score ≥ THRESHOLD_REVIEW."""
        try:
            features = await self._extract_features(meter_id)
            if features is None:
                return None

            scores = {
                "isolation_forest": self.if_model.predict(features["point"]),
                "lstm_ae": self.lstm_model.predict(features["sequence"]),
                "energy_balance": features["energy_balance_score"],
            }

            composite = self.scorer.score(scores)
            severity = self.scorer.classify(composite)

            # Only persist medium/high/critical alerts
            if composite < 0.55:
                return None

            explanation = self.scorer.explain(
                scores,
                features["point"],
                features.get("transformer_code", "Unknown"),
            )

            alert = AnomalyAlert(
                meter_id=meter_id,
                score_isolation_forest=scores["isolation_forest"],
                score_lstm_ae=scores["lstm_ae"],
                score_energy_balance=scores["energy_balance"],
                composite_score=composite,
                severity=severity,
                anomaly_type=explanation.get("anomaly_type"),
                explanation={
                    "summary": explanation["summary"],
                    "factors": explanation["factors"],
                },
                status="open",
            )
            self.db.add(alert)
            await self.db.flush()
            return alert

        except Exception as exc:
            logger.exception("Detection failed for meter %s: %s", meter_id, exc)
            return None

    async def _extract_features(self, meter_id: UUID) -> dict | None:
        """Fetch readings and compute all feature groups."""
        # Get meter metadata
        meter_result = await self.db.execute(select(Meter).where(Meter.id == meter_id))
        meter = meter_result.scalar_one_or_none()
        if meter is None:
            return None

        # Get last 7 days of readings
        cutoff = datetime.now(timezone.utc) - timedelta(days=7)
        readings_result = await self.db.execute(
            select(MeterReading)
            .where(and_(MeterReading.meter_id == meter_id, MeterReading.reading_time >= cutoff))
            .order_by(MeterReading.reading_time)
        )
        readings = readings_result.scalars().all()

        if len(readings) < 20:
            return None

        values = np.array([r.consumption_kwh for r in readings], dtype=np.float32)
        mean_val = float(np.mean(values)) + 1e-8
        std_val = float(np.std(values)) + 1e-8

        # Window averages
        avg_1h = float(np.mean(values[-4:])) if len(values) >= 4 else mean_val
        avg_24h = float(np.mean(values[-96:])) if len(values) >= 96 else mean_val
        avg_7d = mean_val

        # Peer group deviation
        peer_mean, peer_std = await self._peer_stats(meter)
        peer_zscore = (mean_val - peer_mean) / (peer_std + 1e-8)

        # Energy balance score
        eb_score, gap_pct, transformer_code = await self._energy_balance(meter.transformer_id)

        point_features = {
            "ratio_1h_24h": avg_1h / (avg_24h + 1e-8),
            "ratio_24h_7d": avg_24h / (avg_7d + 1e-8),
            "roc": float((values[-1] - values[-2]) / (values[-2] + 1e-8)) if len(values) >= 2 else 0.0,
            "roc_1h": float((avg_1h - avg_24h) / (avg_24h + 1e-8)),
            "peer_deviation_zscore": float(peer_zscore),
            "voltage_deviation": float(abs((readings[-1].voltage or 230) - 230) / 230),
            "power_factor": float(readings[-1].power_factor or 0.92),
            "sanctioned_load_ratio": mean_val / (meter.sanctioned_load_kw + 1e-8),
            "consumption_entropy": float(self._entropy(values)),
            "recon_error": 0.0,  # filled in by lstm model
            "gap_pct": gap_pct,
        }

        # Sequence (last 96 readings, normalized)
        seq = values[-96:] if len(values) >= 96 else values
        seq_norm = (seq - np.mean(seq)) / (np.std(seq) + 1e-8)

        return {
            "point": point_features,
            "sequence": seq_norm.tolist(),
            "energy_balance_score": eb_score,
            "transformer_code": transformer_code,
        }

    async def _peer_stats(self, meter: Meter) -> tuple[float, float]:
        """Get mean/std consumption for peer meters (same type, same transformer)."""
        result = await self.db.execute(
            select(
                func.avg(MeterReading.consumption_kwh),
                func.stddev(MeterReading.consumption_kwh),
            )
            .join(Meter, Meter.id == MeterReading.meter_id)
            .where(
                and_(
                    Meter.transformer_id == meter.transformer_id,
                    Meter.consumer_type == meter.consumer_type,
                    Meter.id != meter.id,
                    MeterReading.reading_time >= datetime.now(timezone.utc) - timedelta(days=7),
                )
            )
        )
        row = result.one()
        peer_mean = float(row[0] or 1.0)
        peer_std = float(row[1] or 0.3)
        return peer_mean, peer_std

    async def _energy_balance(self, transformer_id: UUID) -> tuple[float, float, str]:
        """Compute energy balance gap for the transformer feeding this meter."""
        # Get transformer
        t_result = await self.db.execute(
            select(Transformer).where(Transformer.id == transformer_id)
        )
        transformer = t_result.scalar_one_or_none()
        if transformer is None:
            return 0.0, 0.0, "Unknown"

        cutoff = datetime.now(timezone.utc) - timedelta(days=1)

        # Sum of all downstream meter readings
        downstream_result = await self.db.execute(
            select(func.sum(MeterReading.consumption_kwh))
            .join(Meter, Meter.id == MeterReading.meter_id)
            .where(
                and_(
                    Meter.transformer_id == transformer_id,
                    MeterReading.reading_time >= cutoff,
                )
            )
        )
        total_reported = float(downstream_result.scalar() or 0.0)

        # Estimate delivered (transformer capacity × load% × 24h)
        total_delivered = transformer.capacity_kva * (transformer.current_load_pct / 100) * 24

        if total_delivered < 1.0:
            return 0.0, 0.0, transformer.code

        gap_pct = max(0.0, (total_delivered - total_reported) / total_delivered)
        expected_loss = 0.04  # 4% technical loss

        if gap_pct <= expected_loss:
            return 0.0, gap_pct, transformer.code

        eb_score = min((gap_pct - expected_loss) / 0.16, 1.0)
        return float(eb_score), float(gap_pct), transformer.code

    @staticmethod
    def _entropy(values: np.ndarray) -> float:
        """Shannon entropy of normalized consumption histogram."""
        if len(values) < 2:
            return 0.0
        hist, _ = np.histogram(values, bins=10, density=True)
        hist = hist + 1e-10
        hist /= hist.sum()
        return float(-np.sum(hist * np.log(hist)))

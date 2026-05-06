"""Weighted ensemble scorer — combines IF, LSTM-AE, and Energy Balance scores."""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


class EnsembleScorer:
    """
    Combines three model scores into a single composite anomaly score.

    Score range: 0.0 (normal) → 1.0 (certain anomaly)
    Thresholds:
        ≥ 0.85  → critical  (auto-alert)
        ≥ 0.70  → high
        ≥ 0.60  → medium    (review)
        < 0.60  → low       (log only)
    """

    def __init__(self, weights: dict[str, float] | None = None,
                 thresholds: dict[str, float] | None = None):
        self.weights = weights or {
            "isolation_forest": 0.30,
            "lstm_ae": 0.35,
            "energy_balance": 0.35,
        }
        self.thresholds = thresholds or {
            "critical": 0.85,
            "high": 0.70,
            "medium": 0.60,
        }

    def score(self, scores: dict[str, float]) -> float:
        """Compute composite score as a weighted sum."""
        total_weight = 0.0
        composite = 0.0
        for model, weight in self.weights.items():
            if model in scores:
                composite += weight * scores[model]
                total_weight += weight

        if total_weight == 0:
            return 0.0

        # Re-normalize if some models are missing
        composite = composite / total_weight * sum(self.weights.values())
        return round(min(max(composite, 0.0), 1.0), 4)

    def classify(self, composite: float) -> str:
        """Map composite score to a severity label."""
        if composite >= self.thresholds["critical"]:
            return "critical"
        elif composite >= self.thresholds["high"]:
            return "high"
        elif composite >= self.thresholds["medium"]:
            return "medium"
        return "low"

    def explain(
        self,
        scores: dict[str, float],
        features: dict,
        transformer_code: str = "Unknown",
    ) -> dict:
        """Generate a human-readable explanation dict for the alert."""
        factors = []
        composite = self.score(scores)

        if scores.get("isolation_forest", 0) > 0.4:
            z = features.get("peer_deviation_zscore", 0.0)
            factors.append({
                "model": "isolation_forest",
                "score": round(scores["isolation_forest"], 3),
                "reason": (
                    f"Consumption/load ratio is {abs(z):.1f}σ from peer cluster mean. "
                    f"Isolation Forest places this meter in the anomalous region."
                ),
            })

        if scores.get("lstm_ae", 0) > 0.4:
            err = features.get("recon_error", scores.get("lstm_ae", 0) * 0.1)
            factors.append({
                "model": "lstm_autoencoder",
                "score": round(scores["lstm_ae"], 3),
                "reason": (
                    f"Reconstruction error {err:.4f} exceeds normal threshold. "
                    f"The 24-hour consumption pattern diverges significantly from learned baseline."
                ),
            })

        if scores.get("energy_balance", 0) > 0.4:
            gap = features.get("gap_pct", 0.0) * 100
            factors.append({
                "model": "energy_balance",
                "score": round(scores["energy_balance"], 3),
                "reason": (
                    f"Transformer {transformer_code}: {gap:.1f}% energy gap "
                    f"(expected ≤4% technical loss). Unexplained loss in feeder."
                ),
            })

        # Infer anomaly type from pattern
        anomaly_type = self._infer_type(scores, features)

        summary = self._build_summary(factors, composite, anomaly_type)

        return {
            "summary": summary,
            "factors": factors,
            "anomaly_type": anomaly_type,
        }

    def _infer_type(self, scores: dict, features: dict) -> str:
        """Heuristic anomaly type classification."""
        ratio = features.get("ratio_1h_24h", 1.0)
        z = features.get("peer_deviation_zscore", 0.0)
        load_ratio = features.get("sanctioned_load_ratio", 1.0)

        if ratio < 0.3 and scores.get("lstm_ae", 0) > 0.6:
            return "bypass"
        elif load_ratio > 2.5:
            return "load_mismatch"
        elif z < -2.5 and scores.get("isolation_forest", 0) > 0.6:
            return "tampering"
        elif scores.get("energy_balance", 0) > 0.7:
            return "energy_gap"
        elif scores.get("lstm_ae", 0) > 0.5 and ratio > 0.5:
            return "gradual_drift"
        return "suspicious"

    def _build_summary(self, factors: list, composite: float, anomaly_type: str) -> str:
        n = len(factors)
        if n == 0:
            return "Minor statistical anomaly. Monitoring recommended."
        type_desc = {
            "bypass": "Suspected meter bypass — consumption dropped significantly while transformer load held steady.",
            "load_mismatch": "Consumption inconsistent with declared consumer category. Possible undeclared usage.",
            "tampering": "Pattern consistent with physical meter tampering or meter seal breach.",
            "energy_gap": "Significant energy gap at feeder level. Unaccounted loss exceeds technical limits.",
            "gradual_drift": "Gradual consumption decline over weeks — consistent with slow meter manipulation.",
            "suspicious": "Multiple anomaly indicators triggered. Physical inspection recommended.",
        }
        return type_desc.get(anomaly_type, "Anomaly detected.") + f" ({n} model(s) flagged, score: {composite:.2f})"

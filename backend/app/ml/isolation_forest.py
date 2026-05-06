"""Isolation Forest model wrapper for anomaly detection.

In production this loads a pre-trained sklearn model.
In demo mode (no model file) it falls back to a rule-based heuristic
so the API still returns plausible scores for the demo.
"""
from __future__ import annotations

import os
import logging
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


class IsolationForestModel:
    """Wraps a pre-trained Isolation Forest for online inference."""

    FEATURE_COLS = [
        "ratio_1h_24h", "ratio_24h_7d", "roc", "roc_1h",
        "peer_deviation_zscore", "voltage_deviation", "power_factor",
        "sanctioned_load_ratio", "consumption_entropy",
    ]

    def __init__(self, model_path: str | None = None):
        self._model = None
        self._scaler = None
        if model_path and os.path.exists(model_path):
            try:
                import joblib
                self._model = joblib.load(model_path)
                logger.info("✅ Isolation Forest loaded from %s", model_path)
            except Exception as exc:
                logger.warning("⚠️  Could not load IF model: %s — using heuristic fallback", exc)
        else:
            logger.info("ℹ️  IF model file not found — using heuristic fallback for demo")

    def predict(self, features: dict) -> float:
        """Return an anomaly score in [0, 1].

        Higher = more anomalous.
        """
        if self._model is not None:
            try:
                row = np.array([[features.get(c, 0.0) for c in self.FEATURE_COLS]])
                decision = self._model.decision_function(row)[0]
                # Isolation Forest: negative decision_function → anomaly
                score = float(1 / (1 + np.exp(decision)))
                return round(min(max(score, 0.0), 1.0), 4)
            except Exception as exc:
                logger.warning("IF predict error: %s", exc)

        # Heuristic fallback — uses peer_deviation_zscore
        z = abs(features.get("peer_deviation_zscore", 0.0))
        ratio = features.get("ratio_1h_24h", 1.0)
        load_ratio = features.get("sanctioned_load_ratio", 1.0)

        score = 0.0
        if z > 3.0:
            score += 0.5
        elif z > 2.0:
            score += 0.3
        elif z > 1.5:
            score += 0.15

        if ratio < 0.3 or ratio > 3.0:
            score += 0.3
        elif ratio < 0.5 or ratio > 2.0:
            score += 0.15

        if load_ratio > 2.5:
            score += 0.2

        return round(min(score, 1.0), 4)

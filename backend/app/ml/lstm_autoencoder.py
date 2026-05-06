"""LSTM Autoencoder wrapper for sequential anomaly detection.

Falls back to a reconstruction-error heuristic when model file is absent.
"""
from __future__ import annotations

import os
import logging
import numpy as np

logger = logging.getLogger(__name__)

SEQ_LEN = 96  # 24 hours × 4 (15-min intervals)


class LSTMAEModel:
    """Wraps a pre-trained LSTM Autoencoder for inference."""

    def __init__(self, model_path: str | None = None, threshold_path: str | None = None):
        self._model = None
        self._threshold: float = 0.05  # default

        if model_path and os.path.exists(model_path):
            try:
                import torch
                from app.ml._lstm_arch import LSTMAutoencoder
                state = torch.load(model_path, map_location="cpu")
                self._model = LSTMAutoencoder()
                self._model.load_state_dict(state)
                self._model.eval()
                logger.info("✅ LSTM-AE loaded from %s", model_path)
            except Exception as exc:
                logger.warning("⚠️  Could not load LSTM-AE: %s — heuristic fallback", exc)

        if threshold_path and os.path.exists(threshold_path):
            try:
                self._threshold = float(np.load(threshold_path))
            except Exception:
                pass

    def predict(self, sequence: list[float] | np.ndarray) -> float:
        """Return anomaly score [0, 1] from a 96-step sequence."""
        seq = np.array(sequence, dtype=np.float32)

        if self._model is not None:
            try:
                import torch
                import torch.nn.functional as F
                x = torch.FloatTensor(seq).unsqueeze(0).unsqueeze(-1)
                with torch.no_grad():
                    recon = self._model(x)
                    error = F.mse_loss(recon, x).item()
                score = min(max((error - self._threshold * 0.5) / (self._threshold * 2.5), 0.0), 1.0)
                return round(score, 4)
            except Exception as exc:
                logger.warning("LSTM-AE predict error: %s", exc)

        # Heuristic: measure coefficient of variation and sudden drops
        if len(seq) < 2:
            return 0.0

        mean = float(np.mean(seq)) + 1e-8
        std = float(np.std(seq))
        cv = std / mean  # high CV → more variable (could be normal)

        # Detect sudden drops (bypass pattern)
        mid = len(seq) // 2
        first_half_mean = float(np.mean(seq[:mid])) + 1e-8
        second_half_mean = float(np.mean(seq[mid:]))
        drop_ratio = second_half_mean / first_half_mean

        # Detect flat lines (stuck meter)
        unique_ratio = len(np.unique(np.round(seq, 2))) / len(seq)

        score = 0.0
        if drop_ratio < 0.35:
            score += 0.6  # severe drop
        elif drop_ratio < 0.5:
            score += 0.35

        if unique_ratio < 0.05:
            score += 0.5  # very flat

        if cv > 2.5:
            score += 0.1

        return round(min(score, 1.0), 4)

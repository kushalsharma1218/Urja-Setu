from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np
import pandas as pd


@dataclass
class SequenceBundle:
    sequences: np.ndarray
    meter_ids: list[str]


class FeatureEngineer:
    FEATURE_COLS = [
        "ratio_1h_24h",
        "ratio_24h_7d",
        "roc",
        "roc_1h",
        "peer_deviation_zscore",
        "voltage_deviation",
        "power_factor",
        "sanctioned_load_ratio",
        "consumption_entropy",
    ]

    def build_point_features(self, readings_df: pd.DataFrame, meters_df: pd.DataFrame) -> pd.DataFrame:
        df = readings_df.copy()
        df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
        meters = meters_df[["id", "transformer_id", "consumer_type", "sanctioned_load_kw"]].rename(columns={"id": "meter_id"})
        df = df.merge(meters, on="meter_id", how="left")
        df = df.sort_values(["meter_id", "timestamp"])

        grouped = df.groupby("meter_id", group_keys=False)
        df["avg_1h"] = grouped["consumption_kwh"].transform(lambda s: s.rolling(4, min_periods=1).mean())
        df["avg_24h"] = grouped["consumption_kwh"].transform(lambda s: s.rolling(24, min_periods=1).mean())
        df["avg_7d"] = grouped["consumption_kwh"].transform(lambda s: s.rolling(24 * 7, min_periods=1).mean())
        df["ratio_1h_24h"] = df["avg_1h"] / df["avg_24h"].clip(lower=0.01)
        df["ratio_24h_7d"] = df["avg_24h"] / df["avg_7d"].clip(lower=0.01)
        df["roc"] = grouped["consumption_kwh"].pct_change().replace([np.inf, -np.inf], 0).fillna(0)
        df["roc_1h"] = grouped["avg_1h"].pct_change(4).replace([np.inf, -np.inf], 0).fillna(0)
        df["voltage_deviation"] = ((df["voltage"].fillna(230) - 230).abs() / 230).astype(float)
        df["sanctioned_load_ratio"] = df["consumption_kwh"] / df["sanctioned_load_kw"].clip(lower=0.1)

        peer_group = df.groupby(["transformer_id", "consumer_type", "timestamp"])["consumption_kwh"]
        peer_mean = peer_group.transform("mean")
        peer_std = peer_group.transform("std").fillna(0.3)
        df["peer_deviation_zscore"] = (df["consumption_kwh"] - peer_mean) / peer_std.clip(lower=0.1)

        df["consumption_entropy"] = grouped["consumption_kwh"].transform(
            lambda s: s.rolling(24, min_periods=4).apply(self._entropy, raw=False)
        ).fillna(0.0)

        return df.dropna(subset=self.FEATURE_COLS).reset_index(drop=True)

    def build_sequences(self, readings_df: pd.DataFrame, seq_len: int = 96, limit_per_meter: int = 64) -> SequenceBundle:
        df = readings_df.copy()
        df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
        df = df.sort_values(["meter_id", "timestamp"])
        sequences: list[np.ndarray] = []
        meter_ids: list[str] = []
        for meter_id, group in df.groupby("meter_id"):
            values = group["consumption_kwh"].to_numpy(dtype=np.float32)
            if len(values) < seq_len:
                continue
            normalized = (values - values.mean()) / (values.std() + 1e-8)
            max_windows = min(len(normalized) - seq_len + 1, limit_per_meter)
            for start in range(max_windows):
                sequences.append(normalized[start:start + seq_len].reshape(seq_len, 1))
                meter_ids.append(str(meter_id))
        if not sequences:
            return SequenceBundle(sequences=np.zeros((0, seq_len, 1), dtype=np.float32), meter_ids=[])
        return SequenceBundle(sequences=np.stack(sequences).astype(np.float32), meter_ids=meter_ids)

    @staticmethod
    def _entropy(values: Iterable[float]) -> float:
        arr = np.asarray(list(values), dtype=float)
        if arr.size < 2:
            return 0.0
        hist, _ = np.histogram(arr, bins=10, density=True)
        hist = hist + 1e-10
        hist = hist / hist.sum()
        return float(-np.sum(hist * np.log(hist)))

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from math import cos, pi, sin
from pathlib import Path
from typing import Any
import random
import uuid

import numpy as np
import pandas as pd


@dataclass
class GeneratorConfig:
    n_meters: int = 1000
    days: int = 30
    interval_minutes: int = 60
    seed: int = 42


class BengaluruMeterDataGenerator:
    ZONES = [
        {"name": "Koramangala", "code": "KRM", "lat": 12.9352, "lng": 77.6245, "type": "mixed"},
        {"name": "HSR Layout", "code": "HSR", "lat": 12.9116, "lng": 77.6474, "type": "residential"},
        {"name": "BTM Layout", "code": "BTM", "lat": 12.9166, "lng": 77.6101, "type": "mixed"},
        {"name": "Whitefield", "code": "WTF", "lat": 12.9698, "lng": 77.7500, "type": "commercial"},
        {"name": "Jayanagar", "code": "JNR", "lat": 12.9250, "lng": 77.5938, "type": "residential"},
        {"name": "Electronic City", "code": "ELC", "lat": 12.8399, "lng": 77.6770, "type": "industrial"},
        {"name": "Malleshwaram", "code": "MLW", "lat": 12.9969, "lng": 77.5707, "type": "residential"},
        {"name": "Indiranagar", "code": "INR", "lat": 12.9784, "lng": 77.6408, "type": "mixed"},
    ]

    CONSUMER_PROFILES = {
        "domestic_small": {"consumer_type": "domestic", "load_kw": 2.0, "base_kwh": 0.4, "tariff": "BJ_LT1"},
        "domestic_medium": {"consumer_type": "domestic", "load_kw": 5.0, "base_kwh": 0.9, "tariff": "LT1"},
        "commercial": {"consumer_type": "commercial", "load_kw": 25.0, "base_kwh": 5.0, "tariff": "LT2"},
        "industrial": {"consumer_type": "industrial", "load_kw": 100.0, "base_kwh": 18.0, "tariff": "HT1"},
    }

    TEMP_PROFILE = [22, 24, 27, 30, 28, 24, 23, 23, 24, 24, 22, 21]

    ANOMALIES = {
        "sudden_drop": {"prevalence": 0.035},
        "gradual_drift": {"prevalence": 0.025},
        "load_mismatch": {"prevalence": 0.018},
        "flat_line": {"prevalence": 0.012},
        "periodic_bypass": {"prevalence": 0.01},
    }

    def __init__(self, config: GeneratorConfig | None = None):
        self.config = config or GeneratorConfig()
        random.seed(self.config.seed)
        np.random.seed(self.config.seed)

    def generate(self) -> dict[str, pd.DataFrame]:
        zones = self._build_zones()
        transformers = self._build_transformers(zones)
        meters = self._build_meters(transformers)
        weather = self._build_weather()
        ground_truth = self._build_ground_truth(meters)
        readings = self._build_readings(meters, ground_truth)
        return {
            "zones": zones,
            "transformers": transformers,
            "meters": meters,
            "readings": readings,
            "ground_truth": ground_truth,
            "weather": weather,
        }

    def write_bundle(self, output_dir: str | Path) -> dict[str, pd.DataFrame]:
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        bundle = self.generate()
        for name, frame in bundle.items():
            frame.to_csv(output_path / f"{name}.csv", index=False)
        return bundle

    def _build_zones(self) -> pd.DataFrame:
        rows: list[dict[str, Any]] = []
        for zone in self.ZONES:
            risk_score = round(random.uniform(0.1, 0.9), 3)
            rows.append({
                "id": str(uuid.uuid4()),
                "name": zone["name"],
                "code": zone["code"],
                "center_lat": zone["lat"],
                "center_lng": zone["lng"],
                "risk_level": "critical" if risk_score > 0.75 else "watch" if risk_score > 0.45 else "normal",
                "risk_score": risk_score,
            })
        return pd.DataFrame(rows)

    def _build_transformers(self, zones: pd.DataFrame) -> pd.DataFrame:
        rows: list[dict[str, Any]] = []
        for _, zone in zones.iterrows():
            count = random.randint(10, 15)
            for idx in range(count):
                angle = 2 * pi * idx / count
                rows.append({
                    "id": str(uuid.uuid4()),
                    "zone_id": zone["id"],
                    "zone_code": zone["code"],
                    "code": f"T-{zone['code']}-{idx + 1:02d}",
                    "capacity_kva": random.choice([100, 160, 250, 400, 630]),
                    "lat": zone["center_lat"] + 0.012 * cos(angle) * random.uniform(0.3, 1.0),
                    "lng": zone["center_lng"] + 0.015 * sin(angle) * random.uniform(0.3, 1.0),
                    "current_load_pct": round(random.uniform(45, 95), 1),
                })
        return pd.DataFrame(rows)

    def _build_meters(self, transformers: pd.DataFrame) -> pd.DataFrame:
        rows: list[dict[str, Any]] = []
        profile_names = list(self.CONSUMER_PROFILES.keys())
        weights = [0.55, 0.25, 0.15, 0.05]
        transformers_records = transformers.to_dict("records")
        for index in range(self.config.n_meters):
            transformer = random.choice(transformers_records)
            profile_name = random.choices(profile_names, weights=weights, k=1)[0]
            profile = self.CONSUMER_PROFILES[profile_name]
            rows.append({
                "id": str(uuid.uuid4()),
                "transformer_id": transformer["id"],
                "zone_code": transformer["zone_code"],
                "meter_number": f"BLR-{transformer['zone_code']}-{index + 1:06d}",
                "consumer_type": profile["consumer_type"],
                "tariff_category": profile["tariff"],
                "sanctioned_load_kw": profile["load_kw"],
                "lat": transformer["lat"] + random.uniform(-0.004, 0.004),
                "lng": transformer["lng"] + random.uniform(-0.005, 0.005),
                "profile_name": profile_name,
                "base_kwh": profile["base_kwh"],
            })
        return pd.DataFrame(rows)

    def _build_weather(self) -> pd.DataFrame:
        start = datetime.now(timezone.utc) - timedelta(days=self.config.days)
        timestamps: list[datetime] = []
        current = start.replace(minute=0, second=0, microsecond=0)
        while current <= datetime.now(timezone.utc):
            timestamps.append(current)
            current += timedelta(hours=1)
        rows = []
        for ts in timestamps:
            base = self.TEMP_PROFILE[ts.month - 1]
            rows.append({
                "timestamp": ts.isoformat(),
                "temp_c": round(base + random.gauss(0, 2), 1),
                "humidity": round(max(30, min(95, 70 + random.gauss(0, 8))), 1),
                "rainfall_mm": round(max(0.0, random.gauss(0.8 if ts.month in {6, 7, 8, 9} else 0.15, 0.6)), 2),
            })
        return pd.DataFrame(rows)

    def _build_ground_truth(self, meters: pd.DataFrame) -> pd.DataFrame:
        available = meters["id"].tolist()
        assigned: dict[str, str] = {}
        rows = []
        now = datetime.now(timezone.utc)
        for anomaly_type, config in self.ANOMALIES.items():
            count = int(self.config.n_meters * config["prevalence"])
            candidates = [meter_id for meter_id in available if meter_id not in assigned]
            chosen = random.sample(candidates, min(count, len(candidates)))
            for meter_id in chosen:
                assigned[meter_id] = anomaly_type
                start = now - timedelta(days=random.randint(5, 25))
                end = now
                rows.append({
                    "meter_id": meter_id,
                    "anomaly_type": anomaly_type,
                    "start_time": start.isoformat(),
                    "end_time": end.isoformat(),
                })
        return pd.DataFrame(rows)

    def _build_readings(self, meters: pd.DataFrame, ground_truth: pd.DataFrame) -> pd.DataFrame:
        anomaly_map = {
            row["meter_id"]: (row["anomaly_type"], datetime.fromisoformat(row["start_time"]))
            for _, row in ground_truth.iterrows()
        }
        timestamps: list[datetime] = []
        start = datetime.now(timezone.utc) - timedelta(days=self.config.days)
        current = start.replace(minute=0, second=0, microsecond=0)
        while current <= datetime.now(timezone.utc):
            timestamps.append(current)
            current += timedelta(minutes=self.config.interval_minutes)

        rows: list[dict[str, Any]] = []
        for _, meter in meters.iterrows():
            anomaly_info = anomaly_map.get(meter["id"])
            for ts in timestamps:
                value = self._consumption(float(meter["base_kwh"]), ts)
                if anomaly_info and ts >= anomaly_info[1]:
                    value = self._apply_anomaly(value, ts, anomaly_info[0], float(meter["base_kwh"]), anomaly_info[1])
                rows.append({
                    "meter_id": meter["id"],
                    "timestamp": ts.isoformat(),
                    "consumption_kwh": round(float(value), 4),
                    "voltage": round(random.gauss(230, 3), 1),
                    "current_amp": round(value / 230 * 1000, 2),
                    "power_factor": round(random.gauss(0.92, 0.03), 3),
                    "temperature_c": round(self.TEMP_PROFILE[ts.month - 1] + random.gauss(0, 2), 1),
                })
        return pd.DataFrame(rows)

    def _consumption(self, base_kwh: float, ts: datetime) -> float:
        tod_curve = {
            0: 0.3, 1: 0.2, 2: 0.2, 3: 0.2, 4: 0.25, 5: 0.35,
            6: 0.65, 7: 0.95, 8: 1.0, 9: 0.85, 10: 0.75, 11: 0.75,
            12: 0.82, 13: 0.78, 14: 0.75, 15: 0.78, 16: 0.85, 17: 0.95,
            18: 1.25, 19: 1.35, 20: 1.2, 21: 1.05, 22: 0.75, 23: 0.55,
        }
        seasonal = 1.0 + max(0, (self.TEMP_PROFILE[ts.month - 1] - 25) * 0.07)
        weekend = 1.12 if ts.weekday() >= 5 else 1.0
        return max(0.02, base_kwh * tod_curve.get(ts.hour, 0.5) * seasonal * weekend + np.random.normal(0, 0.15 * base_kwh))

    def _apply_anomaly(self, value: float, ts: datetime, anomaly_type: str, base_kwh: float, start: datetime) -> float:
        if anomaly_type == "sudden_drop":
            return value * 0.25
        if anomaly_type == "gradual_drift":
            weeks_elapsed = max((ts - start).days / 7, 0)
            return value * (0.92 ** weeks_elapsed)
        if anomaly_type == "load_mismatch":
            return value * 2.8
        if anomaly_type == "flat_line":
            return base_kwh * 0.8
        if anomaly_type == "periodic_bypass" and (ts.hour >= 22 or ts.hour <= 5):
            return 0.01
        return value

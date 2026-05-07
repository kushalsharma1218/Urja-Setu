from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main() -> None:
    data_dir = ROOT / "data" / "synthetic"
    model_dir = ROOT / "data" / "models"
    model_dir.mkdir(parents=True, exist_ok=True)

    import pandas as pd

    readings = pd.read_csv(data_dir / "readings.csv")
    meters = pd.read_csv(data_dir / "meters.csv")[["id", "zone_code"]].rename(columns={"id": "meter_id"})
    df = readings.merge(meters, on="meter_id", how="left")
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    df["hour"] = df["timestamp"].dt.hour
    df["day_of_week"] = df["timestamp"].dt.dayofweek

    hourly_profile = (
        df.groupby(["zone_code", "hour"])["consumption_kwh"]
        .mean()
        .reset_index()
        .pivot(index="zone_code", columns="hour", values="consumption_kwh")
        .fillna(0.0)
    )
    weekday_profile = (
        df.groupby(["zone_code", "day_of_week"])["consumption_kwh"]
        .mean()
        .reset_index()
        .pivot(index="zone_code", columns="day_of_week", values="consumption_kwh")
        .fillna(0.0)
    )

    payload = {
        "model_type": "seasonal_forecast_surrogate",
        "description": "Lightweight zone demand baseline used as a TFT-compatible demo artifact.",
        "hourly_profile": {zone: [float(v) for v in values] for zone, values in hourly_profile.iterrows()},
        "weekday_profile": {zone: [float(v) for v in values] for zone, values in weekday_profile.iterrows()},
        "attention_defaults": {
            "temperature": 0.38,
            "day_of_week": 0.25,
            "historical_trend": 0.22,
            "tariff_slab": 0.15,
        },
    }

    output_path = model_dir / "tft_forecaster.json"
    output_path.write_text(json.dumps(payload, indent=2))
    print(f"Saved forecast surrogate artifact to {output_path}")


if __name__ == "__main__":
    main()

from __future__ import annotations

import sys
from pathlib import Path

import joblib
from sklearn.ensemble import IsolationForest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.feature_engineering import FeatureEngineer


def main() -> None:
    data_dir = ROOT / "data" / "synthetic"
    model_dir = ROOT / "data" / "models"
    model_dir.mkdir(parents=True, exist_ok=True)

    import pandas as pd

    readings = pd.read_csv(data_dir / "readings.csv")
    meters = pd.read_csv(data_dir / "meters.csv")
    features = FeatureEngineer().build_point_features(readings, meters)
    if features.empty:
      raise RuntimeError("No point features were generated. Run generate_synthetic_data.py first.")

    sample = features[FeatureEngineer.FEATURE_COLS].sample(
        n=min(len(features), 50000),
        random_state=42,
    )

    model = IsolationForest(
        n_estimators=200,
        contamination=0.08,
        random_state=42,
        n_jobs=-1,
    )
    model.fit(sample)
    output_path = model_dir / "isolation_forest.pkl"
    joblib.dump(model, output_path)
    print(f"Saved Isolation Forest to {output_path}")


if __name__ == "__main__":
    main()

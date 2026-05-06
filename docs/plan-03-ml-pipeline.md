# Plan 03: ML Pipeline — Low-Level Design
## Synthetic Data → Feature Engineering → Model Training → Inference

---

## 1. SYNTHETIC DATA GENERATION

### 1.1 Strategy
We cannot use real BESCOM data. We generate realistic synthetic meter data using domain priors from Bengaluru's actual consumption patterns.

### 1.2 Data Generator Architecture

```python
# ml/src/data_generator.py — Core structure

class BengaluruMeterDataGenerator:
    """
    Generates synthetic smart meter data for 1,000 meters across 8 zones.
    Uses SDV for base profiles, then injects known anomaly patterns.
    """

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
        "domestic_small":  {"load_kw": 2.0, "base_kwh": 3.0,  "variance": 0.4},
        "domestic_medium": {"load_kw": 5.0, "base_kwh": 8.0,  "variance": 0.3},
        "domestic_large":  {"load_kw": 10.0, "base_kwh": 15.0, "variance": 0.35},
        "commercial":      {"load_kw": 25.0, "base_kwh": 40.0, "variance": 0.25},
        "industrial":      {"load_kw": 100.0, "base_kwh": 200.0, "variance": 0.2},
    }

    # Bengaluru seasonal temperature profile (monthly avg °C)
    TEMP_PROFILE = [22, 24, 27, 30, 28, 24, 23, 23, 24, 24, 22, 21]

    def generate(self, n_meters=1000, months=6, interval_min=15):
        """
        Returns:
          - meters_df: DataFrame of meter metadata
          - readings_df: DataFrame of 15-min readings
          - anomalies_ground_truth: DataFrame of injected anomalies
        """
        ...
```

### 1.3 Consumption Patterns (Domain Priors)

```python
def _generate_consumption(self, profile, timestamp):
    """
    Models realistic consumption with:
    1. Time-of-day pattern (peak: 6-9 AM, 6-10 PM)
    2. Day-of-week pattern (weekends higher for domestic)
    3. Seasonal pattern (summer = more AC)
    4. Random noise
    """
    hour = timestamp.hour
    month = timestamp.month
    weekday = timestamp.weekday()

    # Base load from profile
    base = profile["base_kwh"]

    # Time-of-day multiplier
    tod_curve = {
        0: 0.3, 1: 0.2, 2: 0.2, 3: 0.2, 4: 0.2, 5: 0.3,
        6: 0.6, 7: 0.9, 8: 1.0, 9: 0.8, 10: 0.7, 11: 0.7,
        12: 0.8, 13: 0.7, 14: 0.7, 15: 0.7, 16: 0.8, 17: 0.9,
        18: 1.2, 19: 1.3, 20: 1.2, 21: 1.0, 22: 0.7, 23: 0.5,
    }

    # Seasonal multiplier (AC load in summer)
    temp = self.TEMP_PROFILE[month - 1]
    seasonal = 1.0 + max(0, (temp - 25) * 0.08)  # 8% per degree above 25°C

    # Weekend multiplier (domestic stays home)
    weekend = 1.15 if weekday >= 5 else 1.0

    consumption = base * tod_curve[hour] * seasonal * weekend
    noise = np.random.normal(0, profile["variance"] * base)

    return max(0.05, consumption + noise)  # Never negative
```

### 1.4 Anomaly Injection (5 Theft Patterns)

```python
ANOMALY_TYPES = {
    "sudden_drop": {
        # Meter bypass: consumption drops 50-80% overnight
        "description": "Sudden consumption drop indicating meter bypass",
        "injection": lambda readings: readings * np.random.uniform(0.2, 0.5),
        "duration_days": (7, 90),
        "prevalence": 0.03,  # 3% of meters
    },
    "gradual_drift": {
        # Slow meter tampering: consumption decreases 2-5% per week
        "description": "Gradual reduction suggesting slow meter tampering",
        "injection": lambda readings, week: readings * (1 - 0.03 * week),
        "duration_days": (30, 180),
        "prevalence": 0.02,
    },
    "periodic_bypass": {
        # Night bypass: normal during day, zero at night
        "description": "Zero consumption during night hours (periodic bypass)",
        "injection": lambda readings, hour: 0.0 if 22 <= hour or hour <= 5 else readings,
        "duration_days": (14, 60),
        "prevalence": 0.02,
    },
    "load_mismatch": {
        # Sanctioned load fraud: reports domestic, uses commercial
        "description": "Consumption pattern inconsistent with declared consumer type",
        "injection": lambda readings: readings * np.random.uniform(2.0, 4.0),
        "duration_days": (60, 180),
        "prevalence": 0.015,
    },
    "flat_line": {
        # Stuck meter or digital manipulation: same reading repeated
        "description": "Identical readings suggesting meter manipulation",
        "injection": lambda readings: np.full_like(readings, np.median(readings)),
        "duration_days": (7, 30),
        "prevalence": 0.01,
    },
}

# Total anomaly rate: ~10% of meters (100 out of 1000)
# This gives us enough positive examples for detection
```

### 1.5 Output Schema

```
data/synthetic/
├── meters.csv              # 1,000 rows: id, zone, transformer, type, load, lat, lng
├── transformers.csv        # 100 rows: id, zone, capacity, lat, lng
├── readings.csv            # ~17M rows: meter_id, timestamp, kwh, voltage, pf, temp
├── ground_truth.csv        # ~100 rows: meter_id, anomaly_type, start_date, end_date
└── weather.csv             # 6 months hourly: timestamp, temp_c, humidity, rainfall
```

---

## 2. FEATURE ENGINEERING

### 2.1 Feature Categories (27 Features Total)

| # | Feature | Type | How Computed |
|---|---------|------|--------------|
| 1 | `consumption_kwh` | Raw | Direct from reading |
| 2 | `consumption_1h_avg` | Window | Mean of last 4 readings |
| 3 | `consumption_4h_avg` | Window | Mean of last 16 readings |
| 4 | `consumption_24h_avg` | Window | Mean of last 96 readings |
| 5 | `consumption_7d_avg` | Window | Mean of last 672 readings |
| 6 | `consumption_ratio_1h_24h` | Ratio | `1h_avg / 24h_avg` |
| 7 | `consumption_ratio_24h_7d` | Ratio | `24h_avg / 7d_avg` |
| 8 | `rate_of_change` | Derivative | `(current - prev) / prev` |
| 9 | `rate_of_change_1h` | Derivative | 1-hour rate of change |
| 10 | `peer_group_mean` | Peer | Mean of same consumer_type in zone |
| 11 | `peer_deviation_zscore` | Peer | `(meter - peer_mean) / peer_std` |
| 12 | `peer_rank_percentile` | Peer | Percentile within peer group |
| 13 | `voltage` | Raw | Direct from reading |
| 14 | `power_factor` | Raw | Direct from reading |
| 15 | `voltage_deviation` | Derived | `abs(voltage - 230) / 230` |
| 16 | `hour_of_day` | Temporal | 0-23 (cyclical: sin + cos) |
| 17 | `hour_sin` | Temporal | `sin(2π × hour / 24)` |
| 18 | `hour_cos` | Temporal | `cos(2π × hour / 24)` |
| 19 | `day_of_week` | Temporal | 0-6 (cyclical) |
| 20 | `is_weekend` | Temporal | Boolean |
| 21 | `month` | Temporal | 1-12 |
| 22 | `temperature_c` | External | From weather data |
| 23 | `is_holiday` | External | Karnataka holiday calendar |
| 24 | `sanctioned_load_ratio` | Profile | `consumption / sanctioned_load` |
| 25 | `transformer_load_pct` | Topology | `sum_downstream / capacity` |
| 26 | `energy_balance_gap_pct` | Topology | `(delivered - sum_reported) / delivered` |
| 27 | `consumption_entropy` | Statistical | Shannon entropy of 24h pattern |

### 2.2 Feature Pipeline Code

```python
# ml/src/feature_engineering.py

class FeatureEngineer:
    """Transforms raw readings into ML-ready features."""

    def extract_point_features(self, meter_id: str, readings_df: pd.DataFrame) -> pd.DataFrame:
        """Extract features for Isolation Forest (tabular)."""
        df = readings_df[readings_df.meter_id == meter_id].copy()
        df = df.sort_values('reading_time')

        # Window features
        df['avg_1h'] = df['consumption_kwh'].rolling(4).mean()
        df['avg_24h'] = df['consumption_kwh'].rolling(96).mean()
        df['avg_7d'] = df['consumption_kwh'].rolling(672).mean()

        # Ratios
        df['ratio_1h_24h'] = df['avg_1h'] / df['avg_24h'].clip(lower=0.01)
        df['ratio_24h_7d'] = df['avg_24h'] / df['avg_7d'].clip(lower=0.01)

        # Rate of change
        df['roc'] = df['consumption_kwh'].pct_change()
        df['roc_1h'] = df['avg_1h'].pct_change(4)

        # Temporal (cyclical encoding)
        df['hour'] = df['reading_time'].dt.hour
        df['hour_sin'] = np.sin(2 * np.pi * df['hour'] / 24)
        df['hour_cos'] = np.cos(2 * np.pi * df['hour'] / 24)
        df['is_weekend'] = df['reading_time'].dt.weekday >= 5

        return df.dropna()

    def extract_sequences(self, meter_id: str, readings_df: pd.DataFrame,
                          seq_len: int = 96) -> np.ndarray:
        """Extract sequences for LSTM Autoencoder (24h windows)."""
        df = readings_df[readings_df.meter_id == meter_id].sort_values('reading_time')
        values = df['consumption_kwh'].values

        # Normalize per meter
        mean, std = values.mean(), values.std() + 1e-8
        normalized = (values - mean) / std

        # Create sliding windows
        sequences = []
        for i in range(len(normalized) - seq_len):
            sequences.append(normalized[i:i+seq_len])

        return np.array(sequences)  # Shape: (n_windows, 96)
```

---

## 3. MODEL TRAINING

### 3.1 Isolation Forest

```python
# ml/scripts/train_isolation_forest.py

from sklearn.ensemble import IsolationForest
import joblib

def train():
    # Load features
    features_df = load_point_features()  # All meters, all features

    FEATURE_COLS = [
        'ratio_1h_24h', 'ratio_24h_7d', 'roc', 'roc_1h',
        'peer_deviation_zscore', 'voltage_deviation', 'power_factor',
        'sanctioned_load_ratio', 'consumption_entropy',
    ]

    X = features_df[FEATURE_COLS].values

    model = IsolationForest(
        n_estimators=200,
        contamination=0.10,     # We injected ~10% anomalies
        max_samples='auto',
        random_state=42,
        n_jobs=-1,
    )

    model.fit(X)

    # Isolation Forest returns -1 for anomaly, 1 for normal
    # We convert to 0-1 score using decision_function
    # decision_function: negative = anomaly, positive = normal
    # Normalize: score = 1 - sigmoid(decision_function)

    joblib.dump(model, 'data/models/isolation_forest.pkl')
    joblib.dump(FEATURE_COLS, 'data/models/if_feature_cols.pkl')

    # Evaluate on ground truth
    scores = model.decision_function(X)
    normalized = 1 / (1 + np.exp(scores))  # Sigmoid inversion
    evaluate(normalized, features_df['is_anomaly'])

def normalize_if_score(decision_value: float) -> float:
    """Convert IF decision_function to 0-1 anomaly score."""
    return float(1 / (1 + np.exp(decision_value)))
```

### 3.2 LSTM Autoencoder

```python
# ml/scripts/train_lstm_ae.py

import torch
import torch.nn as nn

class LSTMAutoencoder(nn.Module):
    """
    Encoder: LSTM compresses 96-step sequence → latent vector
    Decoder: LSTM reconstructs sequence from latent
    High reconstruction error = anomaly
    """
    def __init__(self, seq_len=96, n_features=1, hidden_dim=64, latent_dim=32):
        super().__init__()
        self.seq_len = seq_len

        # Encoder
        self.encoder_lstm = nn.LSTM(
            input_size=n_features,
            hidden_size=hidden_dim,
            num_layers=2,
            batch_first=True,
            dropout=0.2,
        )
        self.encoder_fc = nn.Linear(hidden_dim, latent_dim)

        # Decoder
        self.decoder_fc = nn.Linear(latent_dim, hidden_dim)
        self.decoder_lstm = nn.LSTM(
            input_size=hidden_dim,
            hidden_size=hidden_dim,
            num_layers=2,
            batch_first=True,
            dropout=0.2,
        )
        self.output_fc = nn.Linear(hidden_dim, n_features)

    def encode(self, x):
        _, (h, _) = self.encoder_lstm(x)
        latent = self.encoder_fc(h[-1])
        return latent

    def decode(self, latent):
        h = self.decoder_fc(latent)
        h = h.unsqueeze(1).repeat(1, self.seq_len, 1)
        out, _ = self.decoder_lstm(h)
        return self.output_fc(out)

    def forward(self, x):
        latent = self.encode(x)
        reconstructed = self.decode(latent)
        return reconstructed


# Training loop
def train_lstm_ae():
    model = LSTMAutoencoder()
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    criterion = nn.MSELoss()

    # Train ONLY on normal sequences
    normal_sequences = load_normal_sequences()  # Filter out known anomalies
    dataset = torch.FloatTensor(normal_sequences).unsqueeze(-1)  # (N, 96, 1)
    loader = DataLoader(dataset, batch_size=64, shuffle=True)

    for epoch in range(50):
        total_loss = 0
        for batch in loader:
            optimizer.zero_grad()
            reconstructed = model(batch)
            loss = criterion(reconstructed, batch)
            loss.backward()
            optimizer.step()
            total_loss += loss.item()

        print(f"Epoch {epoch+1}/50, Loss: {total_loss/len(loader):.6f}")

    # Determine threshold on validation set
    val_errors = compute_reconstruction_errors(model, val_normal)
    threshold = np.percentile(val_errors, 95)  # 95th percentile of normal errors

    torch.save(model.state_dict(), 'data/models/lstm_ae.pt')
    np.save('data/models/lstm_ae_threshold.npy', threshold)

def compute_anomaly_score(model, sequence, threshold):
    """Convert reconstruction error to 0-1 score."""
    with torch.no_grad():
        x = torch.FloatTensor(sequence).unsqueeze(0).unsqueeze(-1)
        reconstructed = model(x)
        error = F.mse_loss(reconstructed, x).item()

    # Normalize: below threshold = 0, 3× threshold = 1.0
    score = min(max((error - threshold * 0.5) / (threshold * 2.5), 0.0), 1.0)
    return score
```

### 3.3 TFT Forecasting (Simplified for Prototype)

```python
# ml/scripts/train_tft.py
# Uses pytorch-forecasting library for TFT

from pytorch_forecasting import TemporalFusionTransformer, TimeSeriesDataSet

def train_tft():
    # Prepare data: zone-level hourly aggregates
    df = load_zone_hourly_data()
    # Columns: zone_id, time_idx, target (kwh), temperature, is_weekend, hour, month

    # Create TimeSeriesDataSet
    training = TimeSeriesDataSet(
        df[df.time_idx <= cutoff],
        time_idx="time_idx",
        target="target_kwh",
        group_ids=["zone_id"],
        max_encoder_length=168,    # 7 days lookback
        max_prediction_length=24,  # 24h forecast
        time_varying_known_reals=["temperature", "hour_sin", "hour_cos"],
        time_varying_unknown_reals=["target_kwh"],
        static_categoricals=["zone_id"],
    )

    train_dataloader = training.to_dataloader(batch_size=32, num_workers=0)

    # Create TFT model
    tft = TemporalFusionTransformer.from_dataset(
        training,
        hidden_size=32,            # Small for fast training
        attention_head_size=2,
        dropout=0.1,
        hidden_continuous_size=16,
        learning_rate=1e-3,
        reduce_on_plateau_patience=4,
    )

    # Train
    trainer = pl.Trainer(max_epochs=30, gradient_clip_val=0.1)
    trainer.fit(tft, train_dataloaders=train_dataloader)

    # Save
    trainer.save_checkpoint('data/models/tft_model.ckpt')

    # Extract attention weights for explainability
    # tft.interpret_output(predictions) → variable importance
```

### 3.4 Ensemble Scoring

```python
# backend/app/ml/ensemble.py

class EnsembleScorer:
    """Weighted ensemble of anomaly detection models."""

    def __init__(self, weights=None):
        self.weights = weights or {
            "isolation_forest": 0.30,
            "lstm_ae": 0.35,
            "energy_balance": 0.35,
        }

    def score(self, scores: dict[str, float]) -> float:
        """
        Composite = Σ(weight_i × score_i)
        All scores are 0.0-1.0.
        """
        composite = sum(
            self.weights[model] * scores[model]
            for model in self.weights
            if model in scores
        )
        return round(min(max(composite, 0.0), 1.0), 4)

    def classify(self, composite: float) -> str:
        if composite >= 0.85:
            return "critical"
        elif composite >= 0.70:
            return "high"
        elif composite >= 0.60:
            return "medium"
        return "low"

    def explain(self, scores: dict, features: dict) -> dict:
        """Generate human-readable explanation."""
        factors = []

        if scores.get("isolation_forest", 0) > 0.5:
            factors.append({
                "model": "isolation_forest",
                "score": scores["isolation_forest"],
                "reason": f"Consumption/load ratio is {features.get('peer_zscore', 0):.1f}σ "
                         f"from peer cluster mean",
            })

        if scores.get("lstm_ae", 0) > 0.5:
            factors.append({
                "model": "lstm_autoencoder",
                "score": scores["lstm_ae"],
                "reason": f"Reconstruction error {features.get('recon_error', 0):.2f} "
                         f"exceeds threshold. Pattern diverges from baseline.",
            })

        if scores.get("energy_balance", 0) > 0.5:
            factors.append({
                "model": "energy_balance",
                "score": scores["energy_balance"],
                "reason": f"Transformer {features.get('transformer_code', '?')}: "
                         f"{features.get('gap_pct', 0):.1f}% energy gap "
                         f"(vs {4.0}% expected technical loss)",
            })

        return {
            "summary": self._generate_summary(factors),
            "factors": factors,
        }
```

---

## 4. MODEL FILES & SIZES

| Model | File | Expected Size | Load Time |
|-------|------|--------------|-----------|
| Isolation Forest | `isolation_forest.pkl` | ~5 MB | <1s |
| IF Feature Columns | `if_feature_cols.pkl` | <1 KB | instant |
| LSTM Autoencoder | `lstm_ae.pt` | ~2 MB | <1s |
| LSTM Threshold | `lstm_ae_threshold.npy` | <1 KB | instant |
| TFT Forecaster | `tft_model.ckpt` | ~15 MB | ~3s |

All models loaded at FastAPI startup via `lifespan` context manager. Zero cold-start per request.

---

## 5. EVALUATION METRICS

| Model | Metric | Target (Prototype) |
|-------|--------|-------------------|
| Isolation Forest | Precision@10% | >0.70 |
| Isolation Forest | Recall@10% | >0.80 |
| LSTM-AE | AUC-ROC | >0.85 |
| LSTM-AE | F1 Score | >0.75 |
| TFT | MAPE (24h) | <8% |
| TFT | RMSE | <50 kWh/zone |
| Ensemble | Precision | >0.80 |
| Ensemble | False Positive Rate | <10% |

---

## 6. TRAINING COMMANDS (Run in Order)

```bash
# Step 1: Generate synthetic data
python ml/scripts/generate_synthetic_data.py --meters 1000 --months 6

# Step 2: Train Isolation Forest (~2 min)
python ml/scripts/train_isolation_forest.py

# Step 3: Train LSTM Autoencoder (~10 min on CPU, ~2 min on GPU)
python ml/scripts/train_lstm_ae.py --epochs 50 --batch-size 64

# Step 4: Train TFT Forecaster (~15 min on CPU, ~5 min on GPU)
python ml/scripts/train_tft.py --epochs 30

# Step 5: Evaluate ensemble
python ml/scripts/evaluate_ensemble.py --ground-truth data/synthetic/ground_truth.csv
```

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

ROOT = Path(__file__).resolve().parents[1]
APP_ROOT = ROOT.parent / "backend"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(APP_ROOT))

from src.feature_engineering import FeatureEngineer
from app.ml._lstm_arch import LSTMAutoencoder


def main() -> None:
    data_dir = ROOT / "data" / "synthetic"
    model_dir = ROOT / "data" / "models"
    model_dir.mkdir(parents=True, exist_ok=True)

    import pandas as pd

    readings = pd.read_csv(data_dir / "readings.csv")
    sequences = FeatureEngineer().build_sequences(readings, seq_len=96, limit_per_meter=24).sequences
    if len(sequences) == 0:
        raise RuntimeError("No sequences were generated. Run generate_synthetic_data.py first.")

    dataset = TensorDataset(torch.tensor(sequences, dtype=torch.float32))
    loader = DataLoader(dataset, batch_size=64, shuffle=True)

    model = LSTMAutoencoder()
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    loss_fn = nn.MSELoss()

    model.train()
    for _ in range(3):
        for (batch,) in loader:
            optimizer.zero_grad()
            recon = model(batch)
            loss = loss_fn(recon, batch)
            loss.backward()
            optimizer.step()

    model.eval()
    with torch.no_grad():
        tensor = torch.tensor(sequences[: min(len(sequences), 2000)], dtype=torch.float32)
        recon = model(tensor)
        errors = torch.mean((recon - tensor) ** 2, dim=(1, 2)).cpu().numpy()

    threshold = float(np.quantile(errors, 0.95))
    torch.save(model.state_dict(), model_dir / "lstm_ae.pt")
    np.save(model_dir / "lstm_ae_threshold.npy", np.array(threshold, dtype=np.float32))
    print(f"Saved LSTM autoencoder to {model_dir / 'lstm_ae.pt'}")
    print(f"Saved threshold {threshold:.6f} to {model_dir / 'lstm_ae_threshold.npy'}")


if __name__ == "__main__":
    main()

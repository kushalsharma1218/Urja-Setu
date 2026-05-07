# Urja-Setu ML Workspace

This directory contains the offline data and model pipeline referenced by the backend and Docker setup.

## Layout

- `src/`: reusable generation and feature-engineering modules
- `scripts/`: runnable entry points for dataset and model artifact creation
- `data/synthetic/`: generated CSV datasets for local experiments
- `data/models/`: trained model artifacts consumed by the backend wrappers

## Quick Start

```bash
cd ml
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/generate_synthetic_data.py
python scripts/train_isolation_forest.py
python scripts/train_lstm_ae.py
python scripts/train_tft.py
```

The backend will continue to work without these artifacts because it ships heuristic fallbacks, but generating them gives you realistic demo inputs and compatible runtime files.

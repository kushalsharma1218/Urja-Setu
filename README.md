# ⚡ Urja-Setu

**Intelligent Grid Assurance & Revenue Protection Platform for BESCOM**

> AI for Bharat Hackathon | PAN IIT Bangalore × Govt. of Karnataka | Theme 8

Urja-Setu is a production-ready smart meter intelligence platform designed to combat electricity theft and optimize grid resilience for BESCOM.

## 🚀 Key Features
- **3-Model Ensemble Anomaly Detection:** Combines Isolation Forest, LSTM Autoencoders, and Feeder Energy Balance.
- **Demand Forecasting:** High-accuracy localized forecasting using Temporal Fusion Transformers (TFT).
- **Automated Revenue Recovery:** Auto-generates legal inspection briefs and calculates estimated revenue loss.
- **Interactive Heatmaps:** Deck.gl-powered visualization of grid risk across Bengaluru zones.

## 🛠 Tech Stack
- **Backend:** FastAPI, PostgreSQL (SQLAlchemy), Redis.
- **Frontend:** React, Vite, Deck.gl, Recharts, MapLibre GL.
- **ML:** PyTorch, scikit-learn, Pandas, NumPy.
- **DevOps:** Docker, Docker Compose, Alembic.

## 📂 Project Structure
- `/backend`: FastAPI application and business logic.
- `/frontend`: React/Vite dashboard.
- `/docs`: Detailed implementation plans and architecture.
- `/ml`: Model training scripts, synthetic data generation, and artifact workspace.

## 🚀 Quick Start
```bash
# Clone the repo
git clone <repo-url>
cd urja-setu

# Start the stack
docker compose up
```

## ML Artifacts
The API works with heuristic fallbacks out of the box, but the repository now also includes an offline ML workspace in [ml/](ml/README.md) for generating synthetic datasets and compatible model artifacts.

## 📄 Documentation
Detailed LLDs are available in the [docs/](docs/) directory.
- [Backend LLD](docs/plan-01-backend-lld.md)
- [Frontend LLD](docs/plan-02-frontend-lld.md)
- [ML Pipeline](docs/plan-03-ml-pipeline.md)
- [DevOps Setup](docs/plan-04-devops-setup.md)

"""Application configuration — all values from environment variables."""
from pydantic_settings import BaseSettings
from pydantic import field_validator
import json


class Settings(BaseSettings):
    # App
    APP_NAME: str = "Urja-Setu"
    DEBUG: bool = False
    API_PREFIX: str = "/api"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://urjasetu:urjasetu_dev@localhost:5432/urjasetu"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # ML Models
    MODEL_DIR: str = "./ml/data/models"
    IF_MODEL_PATH: str = "isolation_forest.pkl"
    LSTM_MODEL_PATH: str = "lstm_ae.pt"
    TFT_MODEL_PATH: str = "tft_model.ckpt"

    # Ensemble weights
    WEIGHT_IF: float = 0.30
    WEIGHT_LSTM: float = 0.35
    WEIGHT_EB: float = 0.35

    # Thresholds
    THRESHOLD_AUTO_ALERT: float = 0.85
    THRESHOLD_REVIEW: float = 0.60

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors(cls, v):
        if isinstance(v, str):
            try:
                return json.loads(v)
            except Exception:
                return [v]
        return v

    class Config:
        env_file = ".env"


settings = Settings()

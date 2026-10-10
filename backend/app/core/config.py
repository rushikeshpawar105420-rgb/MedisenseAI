from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://postgres:admin123@localhost:5432/medisense1"
    MODEL_VERSION: str = "v1.0"
    ALERT_HIGH_THRESHOLD: float = 0.6
    ALERT_CRITICAL_THRESHOLD: float = 0.8
    PREDICTION_INTERVAL_SECONDS: int = 30

    # ── Auth ──────────────────────────────────────────────────────────────
    SECRET_KEY: str = "CHANGE_ME_INSECURE_DEV_ONLY_SECRET"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # ── Cross-dashboard events (Phase 6) ────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()
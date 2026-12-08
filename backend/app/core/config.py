"""
TelecomPulse Morocco — Application configuration.
Reads from environment variables with .env fallback.
"""
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    log_level: str = "INFO"

    # Paths (relative to project root)
    data_raw_path: str = "data/raw"
    data_interim_path: str = "data/interim"
    data_processed_path: str = "data/processed"
    data_reports_path: str = "data/reports"

    # MLflow
    mlflow_tracking_uri: str = "sqlite:///mlruns/mlflow.db"
    mlflow_artifact_root: str = "mlartifacts"
    mlflow_experiment_name: str = "telecompulse-morocco"

    @property
    def resolved_mlflow_uri(self) -> str:
        """Resolve relative sqlite paths against the project root."""
        prefix = "sqlite:///"
        if self.mlflow_tracking_uri.startswith(prefix):
            db_path = self.mlflow_tracking_uri[len(prefix):]
            if not Path(db_path).is_absolute():
                return f"sqlite:///{(PROJECT_ROOT / db_path).as_posix()}"
        return self.mlflow_tracking_uri

    # API
    api_v1_prefix: str = "/api/v1"
    cors_origins: str = "http://localhost:19000,http://localhost:19001,http://10.0.0.136:19000"

    @property
    def raw_dir(self) -> Path:
        return PROJECT_ROOT / self.data_raw_path

    @property
    def interim_dir(self) -> Path:
        return PROJECT_ROOT / self.data_interim_path

    @property
    def processed_dir(self) -> Path:
        return PROJECT_ROOT / self.data_processed_path

    @property
    def reports_dir(self) -> Path:
        return PROJECT_ROOT / self.data_reports_path

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",")]


settings = Settings()

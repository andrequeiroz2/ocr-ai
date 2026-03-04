from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "OCR-AI"
    app_version: str = "0.1.0"

    # Ollama
    local_ollama_url: str
    ollama_model: str
    ollama_timeout_seconds: int

    # PostgreSQL
    postgres_dsn: str

    # Upload
    max_upload_bytes: int

    # Extração
    min_confidence_threshold: float
    max_document_chars: int

    # Logging
    log_level: str
    log_dir: str

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()

from pydantic_settings import BaseSettings
from pathlib import Path
from typing import Optional


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/migration_accel"
    key_vault_url: str = ""
    key_vault_enabled: bool = False
    upload_dir: str = str(Path(__file__).parent.parent / "uploads")
    max_file_size_mb: int = 500
    max_files_per_migration: int = 50
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]
    ollama_enabled: bool = True
    ollama_base_url: str = "http://host.docker.internal:11434"
    ollama_model: str = "qwen2.5:7b"
    ollama_timeout_seconds: int = 20
    llm_confidence_threshold: float = 0.8

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()

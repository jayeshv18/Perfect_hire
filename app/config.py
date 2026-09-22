from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Resume-Job Compatibility Platform"
    app_env: str = Field(default="development", alias="APP_ENV")
    database_url: str = Field(default="sqlite:///./data/app.db", alias="DATABASE_URL")
    upload_dir: str = Field(default="./data/uploads", alias="UPLOAD_DIR")
    processed_dir: str = Field(default="./data/processed", alias="PROCESSED_DIR")
    export_dir: str = Field(default="./data/exports", alias="EXPORT_DIR")
    eligibility_threshold: int = Field(default=60, ge=0, le=100, alias="ELIGIBILITY_THRESHOLD")
    demo_mode: bool = Field(default=True, alias="DEMO_MODE")
    ollama_base_url: str = Field(default="http://localhost:11434", alias="OLLAMA_BASE_URL")
    llm_enabled: bool = Field(default=True, alias="LLM_ENABLED")
    llm_model: str = Field(default="qwen3:4b", alias="LLM_MODEL")
    llm_timeout_seconds: int = Field(default=180, alias="LLM_TIMEOUT_SECONDS")
    llm_model_path: str | None = Field(default=None, alias="LLM_MODEL_PATH")
    llm_context_size: int = Field(default=4096, alias="LLM_CONTEXT_SIZE")
    llm_temperature: float = Field(default=0.2, alias="LLM_TEMPERATURE")
    llm_max_tokens: int = Field(default=512, alias="LLM_MAX_TOKENS")
    embedding_model: str = Field(default="sentence-transformers/all-MiniLM-L6-v2", alias="EMBEDDING_MODEL")
    max_resume_files: int = Field(default=100, alias="MAX_RESUME_FILES")
    max_file_size_mb: int = Field(default=10, alias="MAX_FILE_SIZE_MB")
    supported_resume_extensions: list[str] = Field(
        default=["pdf", "docx", "txt"],
        alias="SUPPORTED_RESUME_EXTENSIONS",
    )
    supported_jd_extensions: list[str] = Field(
        default=["pdf", "docx", "txt"],
        alias="SUPPORTED_JD_EXTENSIONS",
    )

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @field_validator("supported_resume_extensions", "supported_jd_extensions")
    @classmethod
    def normalize_extension_list(cls, value: list[str] | str) -> list[str]:
        if isinstance(value, str):
            value = [item.strip() for item in value.split(",") if item.strip()]
        return [item.lower().strip(".") for item in value]

    @field_validator("llm_model")
    @classmethod
    def validate_model_path(cls, value: str) -> str:
        if not value:
            raise ValueError("LLM_MODEL cannot be empty")
        return value

    def ensure_directories(self) -> None:
        for path in (self.upload_dir, self.processed_dir, self.export_dir):
            Path(path).mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings

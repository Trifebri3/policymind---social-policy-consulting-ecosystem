"""Configuration management for POLICYMIND using Pydantic Settings."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_ENV_FILE = PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    """Typed application settings loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=str(DEFAULT_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Application
    app_name: str = Field(default="POLICYMIND")
    app_version: str = Field(default="0.1.0")
    app_env: Literal["development", "staging", "production", "test"] = Field(default="development")
    debug: bool = Field(default=True)
    api_v1_prefix: str = Field(default="/api/v1")

    # Logging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(default="INFO")
    log_format: Literal["json", "text"] = Field(default="json")
    log_file_path: str = Field(default=str(PROJECT_ROOT / "logs" / "policymind.log"))

    # Relational Database (SQLite default for Sprint 1; PostgreSQL-ready)
    database_url: str = Field(default="sqlite:///./policymind.db")

    # PostgreSQL (Phase 4 ready)
    postgres_host: str = Field(default="127.0.0.1")
    postgres_port: int = Field(default=5432, ge=1, le=65535)
    postgres_db: str = Field(default="policymind")
    postgres_user: str = Field(default="policymind")
    postgres_password: str = Field(default="changeme")

    # Neo4j (Phase 4 ready)
    neo4j_uri: str = Field(default="bolt://127.0.0.1:7687")
    neo4j_user: str = Field(default="neo4j")
    neo4j_password: str = Field(default="changeme")

    # Qdrant (Phase 4 ready)
    qdrant_host: str = Field(default="127.0.0.1")
    qdrant_port: int = Field(default=6333, ge=1, le=65535)
    qdrant_collection: str = Field(default="policymind_chunks")

    # Ollama (Local-First AI ready)
    ollama_base_url: str = Field(default="http://127.0.0.1:11434")

    # Document Intelligence & NLP Preprocessing (Sprint 3A)
    max_upload_size_bytes: int = Field(default=25 * 1024 * 1024, ge=1024)
    chunk_min_tokens: int = Field(default=400, ge=20, le=2000)
    chunk_target_tokens: int = Field(default=550, ge=50, le=2000)
    chunk_max_tokens: int = Field(default=700, ge=50, le=4000)
    chunk_overlap_ratio: float = Field(default=0.12, ge=0.0, le=0.5)
    language_min_confidence: float = Field(default=0.60, ge=0.0, le=1.0)
    language_min_chars: int = Field(default=15, ge=1)

    # Issue Classification (Sprint 3B)
    classification_data_dir: str = Field(default=str(PROJECT_ROOT / "data" / "classification"))
    classification_models_dir: str = Field(default=str(PROJECT_ROOT / "models" / "classification"))
    classification_random_seed: int = Field(default=42)
    classification_default_threshold: float = Field(default=0.5, ge=0.05, le=0.95)

    # Embedding & Semantic Retrieval (Sprint 3F)
    embedding_default_model_id: str = Field(default="multilingual-e5-small-v1")
    embedding_batch_size: int = Field(default=32, ge=1, le=512)
    qdrant_use_in_memory: bool = Field(default=False)
    retrieval_rrf_k: int = Field(default=60, ge=1, le=500)
    retrieval_default_top_k: int = Field(default=10, ge=1, le=100)
    reranker_candidate_limit: int = Field(default=30, ge=5, le=200)

    @property
    def postgres_dsn(self) -> str:
        """Return SQLAlchemy-compatible PostgreSQL connection string."""
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()

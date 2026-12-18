"""Deterministic offline fixtures for Sprint 3F embedding and Qdrant retrieval tests."""

import hashlib
import math
from pathlib import Path
import re

from fastapi.testclient import TestClient
import pytest

from app.core.config import Settings
from app.main import create_app
from app.schemas.nlp.embedding import EmbeddingModelInfo
from app.services.embeddings.embedding_service import EmbeddingBackend

_TOKEN_RE = re.compile(r"[a-z0-9]+")


class DeterministicTestEmbeddingBackend(EmbeddingBackend):
    """Deterministic character/token-hashed unit vector encoder for offline testing."""

    def encode(self, texts: list[str], model: EmbeddingModelInfo) -> list[list[float]]:
        dim = model.embedding_dimension
        vectors: list[list[float]] = []
        for text in texts:
            vec = [0.0] * dim
            # Strip E5 prefixes so query & passage with shared terms align closely
            clean = text.replace("query: ", "").replace("passage: ", "").lower()
            tokens = _TOKEN_RE.findall(clean)
            if not tokens:
                vec[0] = 1.0
            else:
                for tok in tokens:
                    h = int.from_bytes(hashlib.sha256(tok.encode("utf-8")).digest()[:4], "big")
                    vec[h % dim] += 1.0
            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            vectors.append([v / norm for v in vec])
        return vectors


@pytest.fixture
def retrieval_settings(tmp_path: Path) -> Settings:
    db_file = tmp_path / "test_retrieval.db"
    return Settings(
        app_name="POLICYMIND",
        app_version="0.1.0",
        app_env="test",
        debug=True,
        log_level="INFO",
        log_format="json",
        log_file_path=str(tmp_path / "test_retrieval.log"),
        database_url=f"sqlite:///{db_file.as_posix()}",
        qdrant_use_in_memory=True,
        qdrant_collection="test_policymind_chunks",
        postgres_host="127.0.0.1",
        postgres_port=59999,
        neo4j_uri="bolt://127.0.0.1:59998",
    )


@pytest.fixture
def retrieval_client(retrieval_settings: Settings):
    app = create_app(settings=retrieval_settings)
    app.state.embedding_backend = DeterministicTestEmbeddingBackend()
    with TestClient(app) as test_client:
        yield test_client

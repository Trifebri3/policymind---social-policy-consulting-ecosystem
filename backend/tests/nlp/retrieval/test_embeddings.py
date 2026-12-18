"""Tests for embedding model registry, prefix formatting, idempotency, and dimension validation."""

from fastapi.testclient import TestClient
import pytest

from app.schemas.nlp.embedding import EmbeddingGenerateItem, EmbeddingGenerateRequest
from app.services.embeddings.embedding_service import (
    EmbeddingBackend,
    EmbeddingServiceError,
    SentenceTransformerBackend,
)
from app.services.embeddings.model_registry import EmbeddingModelRegistry
from app.services.embeddings.text_preprocessor import format_for_embedding


def test_model_registry_and_prefixes():
    reg = EmbeddingModelRegistry()
    e5 = reg.get("multilingual-e5-small-v1")
    assert e5.embedding_dimension == 384
    assert e5.query_prefix == "query: "
    assert e5.document_prefix == "passage: "

    assert format_for_embedding("ketahanan pangan", e5, is_query=True) == "query: ketahanan pangan"
    assert format_for_embedding("ketahanan pangan", e5, is_query=False) == "passage: ketahanan pangan"

    bge = reg.get("bge-m3-v1")
    assert bge.embedding_dimension == 1024
    assert format_for_embedding("ketahanan pangan", bge, is_query=True) == "ketahanan pangan"


def test_unavailable_sentence_transformers_reports_explicit_error():
    import importlib.util

    if importlib.util.find_spec("sentence_transformers") is None:
        reg = EmbeddingModelRegistry()
        backend = SentenceTransformerBackend()
        with pytest.raises(EmbeddingServiceError) as exc:
            backend.encode(["test"], reg.get("multilingual-e5-small-v1"))
        assert exc.value.error_code == "EMBEDDING_MODEL_UNAVAILABLE"


def test_embedding_generation_batching_and_duplicate_prevention(retrieval_client: TestClient):
    payload = {
        "items": [
            {
                "record_id": "CHK-001",
                "content_type": "chunk",
                "text": "Kekeringan pertanian menurunkan hasil panen petani kecil.",
                "document_id": "DOC-1",
                "chunk_id": "CHK-001",
                "language": "id",
                "domain": "food_security",
                "source_type": "uploaded_document",
                "validation_status": "approved",
                "provenance": {"page": 1},
            },
            {
                "record_id": "CHK-002",
                "content_type": "chunk",
                "text": "Flooding damages rural irrigation canals.",
                "document_id": "DOC-2",
                "chunk_id": "CHK-002",
                "language": "en",
                "domain": "climate",
                "source_type": "uploaded_document",
                "validation_status": "approved",
                "provenance": {"page": 2},
            },
        ],
        "index_to_qdrant": True,
    }

    r1 = retrieval_client.post("/api/v1/embeddings/generate", json=payload)
    assert r1.status_code == 200
    b1 = r1.json()
    assert b1["newly_created"] == 2
    assert b1["duplicates_skipped"] == 0
    assert b1["indexed_to_qdrant"] == 2

    # Second identical request skips duplicates
    r2 = retrieval_client.post("/api/v1/embeddings/generate", json=payload)
    assert r2.status_code == 200
    b2 = r2.json()
    assert b2["newly_created"] == 0
    assert b2["duplicates_skipped"] == 2
    assert b2["indexed_to_qdrant"] == 0

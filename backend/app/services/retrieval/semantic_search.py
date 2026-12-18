"""Dense vector semantic search over Qdrant with relational provenance enrichment."""

from typing import Any

from app.infrastructure.vector_store.vector_repository import VectorRepository
from app.repositories.embedding_repository import EmbeddingRepository
from app.schemas.nlp.embedding import EmbeddingModelInfo
from app.schemas.nlp.retrieval import RetrievalFilters, RetrievalResultItem
from app.services.embeddings.embedding_service import EmbeddingBackend
from app.services.embeddings.text_preprocessor import format_for_embedding
from app.services.retrieval.governance_filter import passes_governance_filter


def run_semantic_search(
    *,
    query: str,
    model: EmbeddingModelInfo,
    backend: EmbeddingBackend,
    vector_repo: VectorRepository,
    embedding_repo: EmbeddingRepository,
    filters: RetrievalFilters,
    top_k: int = 10,
) -> list[RetrievalResultItem]:
    """Embed query, search Qdrant, enforce governance filters, and return grounded results."""
    formatted_query = format_for_embedding(query, model=model, is_query=True)
    query_vec = backend.encode([formatted_query], model=model)[0]

    qdrant_filters: dict[str, Any] = {}
    if filters.content_types:
        qdrant_filters["content_type"] = list(filters.content_types)
    if filters.languages:
        qdrant_filters["language"] = list(filters.languages)
    if filters.domains:
        qdrant_filters["domain"] = list(filters.domains)
    if filters.document_id:
        qdrant_filters["document_id"] = filters.document_id

    # Over-fetch slightly so application-layer governance filtering still yields up to top_k
    raw_hits = vector_repo.search(
        query_vector=query_vec,
        filters=qdrant_filters,
        top_k=max(top_k * 3, 30),
    )
    if not raw_hits:
        return []

    records_by_key = {
        (r.record_id, r.content_type): r for r in embedding_repo.list_all()
    }

    results: list[RetrievalResultItem] = []
    for payload, score in raw_hits:
        rec_id = str(payload.get("record_id", ""))
        ctype = str(payload.get("content_type", ""))
        rel_rec = records_by_key.get((rec_id, ctype))
        if rel_rec is None:
            continue

        if not passes_governance_filter(
            content_type=rel_rec.content_type,
            language=rel_rec.language,
            domain=rel_rec.domain,
            source_type=rel_rec.source_type,
            validation_status=rel_rec.validation_status,
            document_id=rel_rec.document_id,
            filters=filters,
        ):
            continue

        results.append(
            RetrievalResultItem(
                record_id=rel_rec.record_id,
                content_type=rel_rec.content_type,
                document_id=rel_rec.document_id,
                chunk_id=rel_rec.chunk_id,
                content=rel_rec.original_text,
                rank=len(results) + 1,
                score=round(score, 6),
                similarity_score=round(score, 6),
                dense_rank=len(results) + 1,
                retrieval_source="dense_qdrant",
                language=rel_rec.language,
                domain=rel_rec.domain,
                source_type=rel_rec.source_type,
                validation_status=rel_rec.validation_status,
                provenance=dict(rel_rec.provenance_json or {}),
            )
        )
        if len(results) >= top_k:
            break

    return results

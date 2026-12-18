"""BM25 lexical keyword search over authoritative relational records."""

from app.infrastructure.search.bm25_index import BM25Document, BM25Index
from app.repositories.embedding_repository import EmbeddingRepository
from app.schemas.nlp.retrieval import RetrievalFilters, RetrievalResultItem
from app.services.retrieval.governance_filter import passes_governance_filter


def run_keyword_search(
    *,
    query: str,
    embedding_repo: EmbeddingRepository,
    filters: RetrievalFilters,
    top_k: int = 10,
) -> list[RetrievalResultItem]:
    """Build governance-filtered BM25 index and return lexical search results."""
    all_records = embedding_repo.list_all()
    docs: list[BM25Document] = []
    for rec in all_records:
        if not passes_governance_filter(
            content_type=rec.content_type,
            language=rec.language,
            domain=rec.domain,
            source_type=rec.source_type,
            validation_status=rec.validation_status,
            document_id=rec.document_id,
            filters=filters,
        ):
            continue
        docs.append(
            BM25Document(
                record_id=rec.record_id,
                content_type=rec.content_type,
                document_id=rec.document_id,
                chunk_id=rec.chunk_id,
                content=rec.original_text,
                language=rec.language,
                domain=rec.domain,
                source_type=rec.source_type,
                validation_status=rec.validation_status,
                provenance=dict(rec.provenance_json or {}),
            )
        )

    index = BM25Index(docs)
    hits = index.search(query, top_k=top_k)

    results: list[RetrievalResultItem] = []
    for rank_idx, (doc, bm25_score) in enumerate(hits, start=1):
        results.append(
            RetrievalResultItem(
                record_id=doc.record_id,
                content_type=doc.content_type,
                document_id=doc.document_id,
                chunk_id=doc.chunk_id,
                content=doc.content,
                rank=rank_idx,
                score=round(bm25_score, 6),
                bm25_score=round(bm25_score, 6),
                sparse_rank=rank_idx,
                retrieval_source="sparse_bm25",
                language=doc.language,
                domain=doc.domain,
                source_type=doc.source_type,
                validation_status=doc.validation_status,
                provenance=doc.provenance,
            )
        )
    return results

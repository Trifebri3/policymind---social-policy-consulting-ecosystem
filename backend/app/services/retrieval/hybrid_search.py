"""Hybrid search combining Dense Qdrant retrieval and Sparse BM25 via RRF."""

from app.infrastructure.vector_store.vector_repository import VectorRepository
from app.repositories.embedding_repository import EmbeddingRepository
from app.schemas.nlp.embedding import EmbeddingModelInfo
from app.schemas.nlp.retrieval import RetrievalFilters, RetrievalResultItem
from app.services.embeddings.embedding_service import EmbeddingBackend
from app.services.retrieval.keyword_search import run_keyword_search
from app.services.retrieval.rank_fusion import reciprocal_rank_fusion
from app.services.retrieval.semantic_search import run_semantic_search


def run_hybrid_search(
    *,
    query: str,
    model: EmbeddingModelInfo,
    backend: EmbeddingBackend,
    vector_repo: VectorRepository,
    embedding_repo: EmbeddingRepository,
    filters: RetrievalFilters,
    rrf_k: int = 60,
    top_k: int = 10,
    candidate_pool: int = 30,
) -> list[RetrievalResultItem]:
    """Run dense + sparse retrieval and fuse rankings with Reciprocal Rank Fusion."""
    dense = run_semantic_search(
        query=query,
        model=model,
        backend=backend,
        vector_repo=vector_repo,
        embedding_repo=embedding_repo,
        filters=filters,
        top_k=candidate_pool,
    )
    sparse = run_keyword_search(
        query=query,
        embedding_repo=embedding_repo,
        filters=filters,
        top_k=candidate_pool,
    )
    return reciprocal_rank_fusion(dense, sparse, rrf_k=rrf_k, top_k=top_k)

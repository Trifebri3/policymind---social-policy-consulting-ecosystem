"""Semantic, BM25, Hybrid, Reranking, and Index Management API endpoints (Sprint 3F)."""

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.database import get_db
from app.db.qdrant import QdrantManager
from app.infrastructure.vector_store.vector_repository import VectorRepository
from app.schemas.nlp.document import ErrorResponse
from app.schemas.nlp.retrieval import (
    HybridSearchRequest,
    IndexRebuildRequest,
    IndexRebuildResponse,
    IndexStatisticsResponse,
    KeywordSearchRequest,
    RerankRequest,
    RetrievalSearchResponse,
    SemanticSearchRequest,
    UnifiedSearchRequest,
)
from app.services.embeddings.embedding_service import SentenceTransformerBackend
from app.services.retrieval.retrieval_pipeline import RetrievalPipeline, RetrievalPipelineError

router = APIRouter(prefix="/retrieval", tags=["Retrieval"])


def get_retrieval_pipeline(
    request: Request,
    db: Session = Depends(get_db),
) -> RetrievalPipeline:
    """Provide RetrievalPipeline wired with settings, DB, Qdrant, and optional test backends."""
    settings: Settings = request.app.state.settings
    qdrant_mgr: QdrantManager = request.app.state.qdrant
    backend = getattr(request.app.state, "embedding_backend", None) or SentenceTransformerBackend()
    registry = getattr(request.app.state, "embedding_registry", None)
    reranker = getattr(request.app.state, "reranker", None)
    vector_repo = VectorRepository(qdrant_mgr.client, settings.qdrant_collection)
    return RetrievalPipeline(
        settings=settings,
        db=db,
        backend=backend,
        vector_repo=vector_repo,
        registry=registry,
        reranker=reranker,
    )


def _error_response(status_code: int, error_code: str, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error_code=error_code, detail=detail).model_dump(),
    )


@router.post("/semantic", response_model=RetrievalSearchResponse, summary="Dense Qdrant semantic search")
def semantic_search(
    payload: SemanticSearchRequest,
    pipeline: RetrievalPipeline = Depends(get_retrieval_pipeline),
):
    try:
        return pipeline.semantic_search(payload)
    except RetrievalPipelineError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.post("/keyword", response_model=RetrievalSearchResponse, summary="BM25 lexical keyword search")
def keyword_search(
    payload: KeywordSearchRequest,
    pipeline: RetrievalPipeline = Depends(get_retrieval_pipeline),
):
    try:
        return pipeline.keyword_search(payload)
    except RetrievalPipelineError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.post("/hybrid", response_model=RetrievalSearchResponse, summary="Hybrid Dense + BM25 search with RRF")
def hybrid_search(
    payload: HybridSearchRequest,
    pipeline: RetrievalPipeline = Depends(get_retrieval_pipeline),
):
    try:
        return pipeline.hybrid_search(payload)
    except RetrievalPipelineError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.post("/rerank", response_model=RetrievalSearchResponse, summary="Rerank candidate retrieval results")
def rerank_candidates(
    payload: RerankRequest,
    pipeline: RetrievalPipeline = Depends(get_retrieval_pipeline),
):
    try:
        return pipeline.rerank(payload)
    except RetrievalPipelineError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.post("/search", response_model=RetrievalSearchResponse, summary="Unified retrieval endpoint")
def unified_search(
    payload: UnifiedSearchRequest,
    pipeline: RetrievalPipeline = Depends(get_retrieval_pipeline),
):
    try:
        return pipeline.unified_search(payload)
    except RetrievalPipelineError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.get("/index/statistics", response_model=IndexStatisticsResponse, summary="Get vector index statistics")
def index_statistics(
    pipeline: RetrievalPipeline = Depends(get_retrieval_pipeline),
) -> IndexStatisticsResponse:
    return pipeline.get_index_statistics()


@router.post("/index/rebuild", response_model=IndexRebuildResponse, summary="Rebuild Qdrant vector index")
def rebuild_index(
    payload: IndexRebuildRequest,
    pipeline: RetrievalPipeline = Depends(get_retrieval_pipeline),
):
    try:
        return pipeline.rebuild_index(payload)
    except RetrievalPipelineError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)

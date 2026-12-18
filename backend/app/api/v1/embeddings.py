"""Embedding generation and model registry API endpoints (Sprint 3F)."""

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.database import get_db
from app.db.qdrant import QdrantManager
from app.infrastructure.vector_store.vector_repository import VectorRepository
from app.schemas.nlp.document import ErrorResponse
from app.schemas.nlp.embedding import (
    EmbeddingGenerateRequest,
    EmbeddingGenerateResponse,
    EmbeddingModelsResponse,
)
from app.services.embeddings.embedding_service import EmbeddingService, EmbeddingServiceError

router = APIRouter(prefix="/embeddings", tags=["Embeddings"])


def get_embedding_service(
    request: Request,
    db: Session = Depends(get_db),
) -> EmbeddingService:
    """Provide EmbeddingService wired with app settings, DB session, Qdrant, and optional backend."""
    settings: Settings = request.app.state.settings
    qdrant_mgr: QdrantManager = request.app.state.qdrant
    backend = getattr(request.app.state, "embedding_backend", None)
    registry = getattr(request.app.state, "embedding_registry", None)
    vector_repo = VectorRepository(qdrant_mgr.client, settings.qdrant_collection)
    return EmbeddingService(
        settings=settings,
        db=db,
        backend=backend,
        registry=registry,
        vector_repo=vector_repo,
    )


def _error_response(status_code: int, error_code: str, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error_code=error_code, detail=detail).model_dump(),
    )


@router.get(
    "/models",
    response_model=EmbeddingModelsResponse,
    summary="List registered multilingual embedding models",
)
def list_embedding_models(
    service: EmbeddingService = Depends(get_embedding_service),
) -> EmbeddingModelsResponse:
    """Return all registered embedding models and the active default model."""
    return service.list_models()


@router.post(
    "/generate",
    response_model=EmbeddingGenerateResponse,
    summary="Generate embeddings and optionally index to Qdrant",
)
def generate_embeddings(
    payload: EmbeddingGenerateRequest,
    service: EmbeddingService = Depends(get_embedding_service),
):
    """Generate idempotent embeddings for chunks, claims, evidence, or explicit items."""
    try:
        return service.generate(payload)
    except EmbeddingServiceError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)

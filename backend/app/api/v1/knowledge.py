"""Knowledge Base governance, publishing, and outbox sync API endpoints (Sprint 4A)."""

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.database import get_db
from app.db.neo4j import Neo4jManager
from app.db.qdrant import QdrantManager
from app.infrastructure.neo4j.neo4j_client import Neo4jGraphClient
from app.infrastructure.vector_store.vector_repository import VectorRepository
from app.schemas.nlp.document import ErrorResponse
from app.schemas.nlp.knowledge import (
    KnowledgeItemSchema,
    KnowledgePublishRequest,
    KnowledgePublishResponse,
    KnowledgeStatisticsResponse,
    ReviewQueueResponse,
    SyncStatusResponse,
)
from app.services.graph.graph_repository import Neo4jGraphRepository
from app.services.knowledge_base.publishing_service import (
    KnowledgeService,
    KnowledgeServiceError,
)

router = APIRouter(prefix="/knowledge", tags=["Knowledge Base"])


def get_knowledge_service(
    request: Request,
    db: Session = Depends(get_db),
) -> KnowledgeService:
    settings: Settings = request.app.state.settings
    graph_repo = getattr(request.app.state, "graph_repo", None)
    if graph_repo is None:
        neo4j_mgr: Neo4jManager = request.app.state.neo4j
        graph_repo = Neo4jGraphRepository(Neo4jGraphClient(neo4j_mgr.driver))

    qdrant_mgr: QdrantManager = request.app.state.qdrant
    backend = getattr(request.app.state, "embedding_backend", None)
    model = getattr(request.app.state, "embedding_model", None)
    vector_repo = VectorRepository(qdrant_mgr.client, settings.qdrant_collection) if backend is not None else None

    return KnowledgeService(
        settings=settings,
        db=db,
        graph_repo=graph_repo,
        vector_repo=vector_repo,
        embedding_backend=backend,
        embedding_model=model,
    )


def _error_response(status_code: int, error_code: str, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error_code=error_code, detail=detail).model_dump(),
    )


@router.get("/statistics", response_model=KnowledgeStatisticsResponse, summary="Knowledge Base statistics")
def knowledge_statistics(
    service: KnowledgeService = Depends(get_knowledge_service),
) -> KnowledgeStatisticsResponse:
    return service.get_statistics()


@router.get("/review-queue", response_model=ReviewQueueResponse, summary="List pending review candidates")
def review_queue(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    service: KnowledgeService = Depends(get_knowledge_service),
) -> ReviewQueueResponse:
    return service.get_review_queue(page=page, page_size=page_size)


@router.get("/sync-status", response_model=SyncStatusResponse, summary="Transactional outbox sync status")
def sync_status(
    service: KnowledgeService = Depends(get_knowledge_service),
) -> SyncStatusResponse:
    return service.get_sync_status()


@router.post("/publish", response_model=KnowledgePublishResponse, summary="Publish reviewed knowledge")
def publish_knowledge(
    payload: KnowledgePublishRequest,
    service: KnowledgeService = Depends(get_knowledge_service),
):
    try:
        return service.publish(payload)
    except KnowledgeServiceError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)


@router.get("/{knowledge_id}", response_model=KnowledgeItemSchema, summary="Get Knowledge Base item details")
def get_knowledge_item(
    knowledge_id: str,
    service: KnowledgeService = Depends(get_knowledge_service),
):
    try:
        return service.get_knowledge_item(knowledge_id)
    except KnowledgeServiceError as exc:
        return _error_response(exc.status_code, exc.error_code, exc.detail)

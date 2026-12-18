"""Conversational Policy Assistant API endpoints (Asisten Kebijakan)."""

from fastapi import APIRouter, Depends, File, Header, Query, Request, UploadFile
from fastapi.responses import JSONResponse, StreamingResponse
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.database import get_db
from app.db.neo4j import Neo4jManager
from app.infrastructure.neo4j.neo4j_client import Neo4jGraphClient
from app.nlp.ingestion import DocumentIngestionError
from app.schemas.conversation import (
    ConversationAttachmentSchema,
    ConversationCreateRequest,
    ConversationDetailSchema,
    ConversationSummarySchema,
    ConversationUpdateRequest,
    MessageCreateRequest,
    PaginatedConversationsResponse,
    SendMessageResponse,
)
from app.schemas.nlp.document import ErrorResponse
from app.services.conversation.conversation_service import ConversationError, ConversationService
from app.services.graph.graph_repository import Neo4jGraphRepository
from app.services.monitoring.monitoring_service import MonitoringError, get_workflow_snapshot, stream_sse_events

router = APIRouter(prefix="/conversations", tags=["Asisten Kebijakan"])


def get_conversation_service(
    request: Request,
    db: Session = Depends(get_db),
) -> ConversationService:
    settings: Settings = request.app.state.settings
    graph_repo = getattr(request.app.state, "graph_repo", None)
    if graph_repo is None:
        neo4j_mgr: Neo4jManager = request.app.state.neo4j
        graph_repo = Neo4jGraphRepository(Neo4jGraphClient(neo4j_mgr.driver))
    return ConversationService(settings=settings, db=db, graph_repo=graph_repo)


def _err(status_code: int, error_code: str, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error_code=error_code, detail=detail).model_dump(),
    )


@router.post("", response_model=ConversationSummarySchema, summary="Create a policy assistant conversation")
def create_conversation(
    payload: ConversationCreateRequest,
    x_tenant_id: str = Header(default="default_tenant"),
    x_user_id: str = Header(default="anonymous"),
    service: ConversationService = Depends(get_conversation_service),
) -> ConversationSummarySchema:
    return service.create_conversation(payload, tenant_id=x_tenant_id, user_id=x_user_id)


@router.get("", response_model=PaginatedConversationsResponse, summary="List policy assistant conversations")
def list_conversations(
    project_id: str | None = Query(default=None),
    status: str | None = Query(default=None),
    search: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    x_tenant_id: str = Header(default="default_tenant"),
    service: ConversationService = Depends(get_conversation_service),
) -> PaginatedConversationsResponse:
    return service.list_conversations(
        tenant_id=x_tenant_id,
        project_id=project_id,
        status=status,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.get("/{conversation_id}", response_model=ConversationDetailSchema, summary="Get conversation details")
def get_conversation(
    conversation_id: str,
    x_tenant_id: str = Header(default="default_tenant"),
    service: ConversationService = Depends(get_conversation_service),
):
    try:
        return service.get_conversation(conversation_id, tenant_id=x_tenant_id)
    except ConversationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.patch("/{conversation_id}", response_model=ConversationSummarySchema, summary="Rename or archive conversation")
def update_conversation(
    conversation_id: str,
    payload: ConversationUpdateRequest,
    x_tenant_id: str = Header(default="default_tenant"),
    service: ConversationService = Depends(get_conversation_service),
):
    try:
        return service.update_conversation(conversation_id, payload, tenant_id=x_tenant_id)
    except ConversationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.post("/{conversation_id}/messages", response_model=SendMessageResponse, summary="Send a message to PolicyMind Assistant")
def send_message(
    conversation_id: str,
    payload: MessageCreateRequest,
    x_tenant_id: str = Header(default="default_tenant"),
    service: ConversationService = Depends(get_conversation_service),
):
    try:
        return service.send_message(conversation_id, payload, tenant_id=x_tenant_id)
    except ConversationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.post(
    "/{conversation_id}/attachments",
    response_model=ConversationAttachmentSchema,
    summary="Attach and extract a document within a conversation",
)
async def attach_document(
    conversation_id: str,
    file: UploadFile = File(...),
    x_tenant_id: str = Header(default="default_tenant"),
    service: ConversationService = Depends(get_conversation_service),
):
    try:
        content = await file.read()
        return service.attach_document(
            conversation_id,
            tenant_id=x_tenant_id,
            content=content,
            filename=file.filename,
            declared_mime_type=file.content_type,
        )
    except ConversationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)
    except DocumentIngestionError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.post("/{conversation_id}/reports", summary="Generate an immutable Draft Decision Report for this conversation")
def generate_report_for_conversation(
    conversation_id: str,
    language: str = Query(default="id"),
    x_tenant_id: str = Header(default="default_tenant"),
    service: ConversationService = Depends(get_conversation_service),
):
    try:
        return service.generate_conversation_report(conversation_id, tenant_id=x_tenant_id, language=language)
    except ConversationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)


@router.get("/{conversation_id}/events", summary="Stream SSE workflow events for a conversation")
def stream_conversation_events(
    conversation_id: str,
    last_event_id: int = Header(default=0, alias="Last-Event-ID"),
    x_tenant_id: str = Header(default="default_tenant"),
    db: Session = Depends(get_db),
    service: ConversationService = Depends(get_conversation_service),
):
    try:
        conv = service.get_conversation(conversation_id, tenant_id=x_tenant_id)
        if not conv.active_run_id:
            return _err(404, "NO_ACTIVE_RUN", "No workflow run associated with this conversation.")
        get_workflow_snapshot(db, run_id=conv.active_run_id, tenant_id=x_tenant_id)
        return StreamingResponse(
            stream_sse_events(db, run_id=conv.active_run_id, tenant_id=x_tenant_id, last_event_id=last_event_id),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )
    except ConversationError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)
    except MonitoringError as exc:
        return _err(exc.status_code, exc.error_code, exc.detail)

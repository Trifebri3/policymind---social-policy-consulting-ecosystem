"""FastAPI application factory for POLICYMIND."""

import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1.alignment import router as alignment_router
from app.api.v1.auth import router as auth_router
from app.api.v1.claims import router as claims_router
from app.api.v1.classification import router as classification_router
from app.api.v1.conversations import router as conversations_router
from app.api.v1.documents import router as documents_router
from app.api.v1.embeddings import router as embeddings_router
from app.api.v1.entities import router as entities_router
from app.api.v1.entity_resolution import router as entity_resolution_router
from app.api.v1.evidence_links import router as evidence_links_router
from app.api.v1.graph import router as graph_router
from app.api.v1.graph_analytics import router as graph_analytics_router
from app.api.v1.health import router as health_router
from app.api.v1.interventions import router as interventions_router
from app.api.v1.knowledge import router as knowledge_router
from app.api.v1.monitoring import monitoring_router, notifications_router
from app.api.v1.orchestration import router as orchestration_router
from app.api.v1.policies import router as policies_router
from app.api.v1.portfolio import router as portfolio_router
from app.api.v1.program_matching import router as program_matching_router
from app.api.v1.programs import router as programs_router
from app.api.v1.relations import router as relations_router
from app.api.v1.retrieval import router as retrieval_router
from app.api.v1.evaluations import router as evaluations_router
from app.api.v1.reports import router as reports_router
from app.api.v1.root_cause import router as root_cause_router
from app.api.v1.synthesis import router as synthesis_router
from app.api.v1.sdg import router as sdg_router
from app.api.v1.system_thinking import router as system_thinking_router
from app.api.v1.workflows import agents_router, workflows_router
from app.core.config import Settings, get_settings
from app.core.logging import get_logger, setup_logging
from app.db.database import DatabaseManager
from app.db.models import UserRecord
from app.db.neo4j import Neo4jManager
from app.db.qdrant import QdrantManager
from app.db.seed import seed_all


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Manage application startup and graceful shutdown of DB connections."""
    settings: Settings = app.state.settings
    logger = get_logger("policymind.app")
    logger.info("Starting %s v%s (%s)", settings.app_name, settings.app_version, settings.app_env)

    db_manager = DatabaseManager(settings)
    db_manager.create_tables()

    if settings.app_env != "test":
        seed_session = db_manager.session_factory()
        try:
            if seed_session.query(UserRecord).count() == 0:
                seed_all(seed_session)
                logger.info("Initial MySQL accounts and synthetic seed data populated.")
        finally:
            seed_session.close()

    app.state.db = db_manager
    app.state.neo4j = Neo4jManager(settings)
    app.state.qdrant = QdrantManager(settings)

    yield

    logger.info("Shutting down %s", settings.app_name)
    app.state.db.close()
    app.state.neo4j.close()
    app.state.qdrant.close()


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    resolved_settings = settings or get_settings()
    setup_logging(resolved_settings)
    logger = get_logger("policymind.http")

    app = FastAPI(
        title=resolved_settings.app_name,
        version=resolved_settings.app_version,
        description="Agentic NLP & System Thinking Decision-Support Platform",
        debug=resolved_settings.debug,
        lifespan=lifespan,
    )
    app.state.settings = resolved_settings

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-Id"],
    )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error on %s %s: %s", request.method, request.url.path, exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )

    @app.middleware("http")
    async def log_requests(request: Request, call_next) -> Response:
        request_id = request.headers.get("X-Request-Id") or f"req-{uuid.uuid4().hex[:12]}"
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        response.headers["X-Request-Id"] = request_id
        logger.info(
            "[%s] %s %s -> %s (%.2fms)",
            request_id,
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
        return response

    app.include_router(health_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(auth_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(conversations_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(documents_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(classification_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(entity_resolution_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(entities_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(relations_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(claims_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(evidence_links_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(embeddings_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(retrieval_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(knowledge_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(graph_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(graph_analytics_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(root_cause_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(system_thinking_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(sdg_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(policies_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(alignment_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(interventions_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(programs_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(program_matching_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(portfolio_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(orchestration_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(workflows_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(agents_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(synthesis_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(reports_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(evaluations_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(monitoring_router, prefix=resolved_settings.api_v1_prefix)
    app.include_router(notifications_router, prefix=resolved_settings.api_v1_prefix)

    frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    serve_spa = resolved_settings.app_env == "production" and (frontend_dist / "index.html").is_file()

    if serve_spa:
        if (frontend_dist / "assets").is_dir():
            app.mount("/assets", StaticFiles(directory=str(frontend_dist / "assets")), name="spa-assets")

        @app.get("/", include_in_schema=False)
        def spa_root() -> FileResponse:
            return FileResponse(str(frontend_dist / "index.html"))

        @app.get("/{full_path:path}", include_in_schema=False)
        def spa_fallback(full_path: str) -> FileResponse:
            if full_path.startswith(("api/", "docs", "redoc", "openapi.json")):
                raise HTTPException(status_code=404, detail="Not Found")
            dist_root = frontend_dist.resolve()
            candidate = (frontend_dist / full_path).resolve()
            if candidate.is_file() and str(candidate).startswith(str(dist_root)):
                return FileResponse(str(candidate))
            return FileResponse(str(frontend_dist / "index.html"))
    else:

        @app.get("/", tags=["Root"], summary="Service root")
        def root() -> dict[str, str]:
            return {
                "application": resolved_settings.app_name,
                "version": resolved_settings.app_version,
                "status": "running",
                "docs": "/docs",
                "health": f"{resolved_settings.api_v1_prefix}/health",
            }

    return app


app = create_app()

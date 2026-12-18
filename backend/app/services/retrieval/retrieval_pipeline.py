"""Unified Retrieval Pipeline orchestrating query processing, search, fusion, reranking, and index admin."""

import time

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.infrastructure.vector_store.vector_repository import VectorPoint, VectorRepository
from app.repositories.embedding_repository import EmbeddingRepository
from app.schemas.nlp.retrieval import (
    HybridSearchRequest,
    IndexRebuildRequest,
    IndexRebuildResponse,
    IndexStatisticsResponse,
    KeywordSearchRequest,
    RerankRequest,
    RetrievalFilters,
    RetrievalResultItem,
    RetrievalSearchResponse,
    SemanticSearchRequest,
    UnifiedSearchRequest,
)
from app.services.embeddings.embedding_service import EmbeddingBackend, EmbeddingServiceError
from app.services.embeddings.model_registry import EmbeddingModelRegistry
from app.services.embeddings.text_preprocessor import format_for_embedding
from app.services.retrieval.hybrid_search import run_hybrid_search
from app.services.retrieval.keyword_search import run_keyword_search
from app.services.retrieval.query_processor import process_query
from app.services.retrieval.reranker import CrossEncoderReranker, RerankerInterface
from app.services.retrieval.semantic_search import run_semantic_search


class RetrievalPipelineError(Exception):
    """Structured error raised by RetrievalPipeline."""

    def __init__(self, error_code: str, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.error_code = error_code
        self.detail = detail
        self.status_code = status_code


class RetrievalPipeline:
    """Coordinates Sprint 3F dense, sparse, hybrid, reranked retrieval and index administration."""

    def __init__(
        self,
        settings: Settings,
        db: Session,
        backend: EmbeddingBackend,
        vector_repo: VectorRepository,
        registry: EmbeddingModelRegistry | None = None,
        reranker: RerankerInterface | None = None,
    ) -> None:
        self._settings = settings
        self._db = db
        self._backend = backend
        self._vector_repo = vector_repo
        self._registry = registry or EmbeddingModelRegistry()
        self._embedding_repo = EmbeddingRepository(db)
        self._reranker = reranker or CrossEncoderReranker()

    def _merge_content_types(
        self,
        filters: RetrievalFilters,
        top_level_types,
    ) -> RetrievalFilters:
        if top_level_types and not filters.content_types:
            return filters.model_copy(update={"content_types": top_level_types})
        return filters

    def semantic_search(self, request: SemanticSearchRequest) -> RetrievalSearchResponse:
        start = time.perf_counter()
        pq = process_query(request.query, request.language)
        filters = self._merge_content_types(request.filters, request.content_types)
        try:
            model = self._registry.get(request.model_id or self._settings.embedding_default_model_id)
            results = run_semantic_search(
                query=pq.normalized_query,
                model=model,
                backend=self._backend,
                vector_repo=self._vector_repo,
                embedding_repo=self._embedding_repo,
                filters=filters,
                top_k=request.top_k,
            )
        except KeyError as exc:
            raise RetrievalPipelineError("MODEL_NOT_FOUND", str(exc), 404) from exc
        except EmbeddingServiceError as exc:
            raise RetrievalPipelineError(exc.error_code, exc.detail, exc.status_code) from exc
        except Exception as exc:
            raise RetrievalPipelineError("VECTOR_STORE_ERROR", f"Qdrant search failed: {exc}", 503) from exc

        latency = round((time.perf_counter() - start) * 1000.0, 2)
        return RetrievalSearchResponse(
            query=request.query,
            processed_query=pq,
            retrieval_method="dense_semantic",
            total_candidates=len(results),
            results=results,
            latency_ms=latency,
        )

    def keyword_search(self, request: KeywordSearchRequest) -> RetrievalSearchResponse:
        start = time.perf_counter()
        pq = process_query(request.query, request.language)
        filters = self._merge_content_types(request.filters, request.content_types)
        results = run_keyword_search(
            query=pq.normalized_query,
            embedding_repo=self._embedding_repo,
            filters=filters,
            top_k=request.top_k,
        )
        latency = round((time.perf_counter() - start) * 1000.0, 2)
        return RetrievalSearchResponse(
            query=request.query,
            processed_query=pq,
            retrieval_method="sparse_bm25",
            total_candidates=len(results),
            results=results,
            latency_ms=latency,
        )

    def hybrid_search(self, request: HybridSearchRequest) -> RetrievalSearchResponse:
        start = time.perf_counter()
        pq = process_query(request.query, request.language)
        filters = self._merge_content_types(request.filters, request.content_types)
        try:
            model = self._registry.get(request.model_id or self._settings.embedding_default_model_id)
            results = run_hybrid_search(
                query=pq.normalized_query,
                model=model,
                backend=self._backend,
                vector_repo=self._vector_repo,
                embedding_repo=self._embedding_repo,
                filters=filters,
                rrf_k=request.rrf_k,
                top_k=request.top_k,
                candidate_pool=self._settings.reranker_candidate_limit,
            )
        except KeyError as exc:
            raise RetrievalPipelineError("MODEL_NOT_FOUND", str(exc), 404) from exc
        except EmbeddingServiceError as exc:
            raise RetrievalPipelineError(exc.error_code, exc.detail, exc.status_code) from exc

        latency = round((time.perf_counter() - start) * 1000.0, 2)
        return RetrievalSearchResponse(
            query=request.query,
            processed_query=pq,
            retrieval_method="hybrid_rrf",
            total_candidates=len(results),
            results=results,
            latency_ms=latency,
        )

    def rerank(self, request: RerankRequest) -> RetrievalSearchResponse:
        start = time.perf_counter()
        pq = process_query(request.query)
        items = [
            RetrievalResultItem(
                record_id=c.record_id,
                content_type=c.content_type,
                document_id=c.document_id,
                chunk_id=c.chunk_id,
                content=c.content,
                rank=c.initial_rank,
                score=c.initial_score,
                retrieval_source="candidate",
                language=c.language,
                domain=c.domain,
                source_type=c.source_type,
                validation_status=c.validation_status,
                provenance=c.provenance,
            )
            for c in request.candidates
        ]
        reranked, warning = self._reranker.rerank(
            query=pq.normalized_query,
            candidates=items,
            top_k=request.top_k,
            candidate_limit=self._settings.reranker_candidate_limit,
        )
        latency = round((time.perf_counter() - start) * 1000.0, 2)
        return RetrievalSearchResponse(
            query=request.query,
            processed_query=pq,
            retrieval_method="reranked" if not warning else "rerank_fallback",
            total_candidates=len(items),
            results=reranked,
            warnings=[warning] if warning else [],
            latency_ms=latency,
        )

    def unified_search(self, request: UnifiedSearchRequest) -> RetrievalSearchResponse:
        start = time.perf_counter()
        pq = process_query(request.query, request.language)
        filters = self._merge_content_types(request.filters, request.content_types)
        warnings: list[str] = []

        use_dense = request.retrieval.semantic
        use_sparse = request.retrieval.keyword
        if not use_dense and not use_sparse:
            raise RetrievalPipelineError("INVALID_RETRIEVAL_OPTIONS", "At least one of semantic or keyword must be enabled.", 400)

        pool_k = max(request.top_k, self._settings.reranker_candidate_limit) if request.retrieval.rerank else request.top_k

        try:
            if use_dense and use_sparse:
                model = self._registry.get(request.model_id or self._settings.embedding_default_model_id)
                candidates = run_hybrid_search(
                    query=pq.normalized_query,
                    model=model,
                    backend=self._backend,
                    vector_repo=self._vector_repo,
                    embedding_repo=self._embedding_repo,
                    filters=filters,
                    rrf_k=request.retrieval.rrf_k,
                    top_k=pool_k,
                    candidate_pool=max(pool_k, 30),
                )
                method = "hybrid_rrf"
            elif use_dense:
                model = self._registry.get(request.model_id or self._settings.embedding_default_model_id)
                candidates = run_semantic_search(
                    query=pq.normalized_query,
                    model=model,
                    backend=self._backend,
                    vector_repo=self._vector_repo,
                    embedding_repo=self._embedding_repo,
                    filters=filters,
                    top_k=pool_k,
                )
                method = "dense_semantic"
            else:
                candidates = run_keyword_search(
                    query=pq.normalized_query,
                    embedding_repo=self._embedding_repo,
                    filters=filters,
                    top_k=pool_k,
                )
                method = "sparse_bm25"
        except KeyError as exc:
            raise RetrievalPipelineError("MODEL_NOT_FOUND", str(exc), 404) from exc
        except EmbeddingServiceError as exc:
            raise RetrievalPipelineError(exc.error_code, exc.detail, exc.status_code) from exc

        total_candidates = len(candidates)
        if request.retrieval.rerank and candidates:
            candidates, warn = self._reranker.rerank(
                query=pq.normalized_query,
                candidates=candidates,
                top_k=request.top_k,
                candidate_limit=self._settings.reranker_candidate_limit,
            )
            if warn:
                warnings.append(warn)
            else:
                method = f"{method}_reranked"
        else:
            candidates = candidates[: request.top_k]

        latency = round((time.perf_counter() - start) * 1000.0, 2)
        return RetrievalSearchResponse(
            query=request.query,
            processed_query=pq,
            retrieval_method=method,
            total_candidates=total_candidates,
            results=candidates,
            warnings=warnings,
            latency_ms=latency,
        )

    def get_index_statistics(self) -> IndexStatisticsResponse:
        rel_stats = self._embedding_repo.get_statistics()
        try:
            q_stats = self._vector_repo.get_statistics()
            q_connected = bool(q_stats.get("connected", False))
            q_points = q_stats.get("points_count")
            q_dim = q_stats.get("vector_dimension")
        except Exception:
            q_connected = False
            q_points = None
            q_dim = None

        return IndexStatisticsResponse(
            collection_name=self._settings.qdrant_collection,
            total_relational_embeddings=int(rel_stats["total"]),  # type: ignore[arg-type]
            qdrant_connected=q_connected,
            qdrant_points_count=q_points,
            vector_dimension=q_dim,
            by_content_type=dict(rel_stats["by_content_type"]),  # type: ignore[arg-type]
            by_validation_status=dict(rel_stats["by_validation_status"]),  # type: ignore[arg-type]
        )

    def rebuild_index(self, request: IndexRebuildRequest) -> IndexRebuildResponse:
        if self._settings.app_env == "production":
            raise RetrievalPipelineError(
                "AUTHORIZATION_REQUIRED",
                "Index rebuild is restricted to administrators and disabled in production without RBAC.",
                status_code=403,
            )

        try:
            model = self._registry.get(request.model_id or self._settings.embedding_default_model_id)
        except KeyError as exc:
            raise RetrievalPipelineError("MODEL_NOT_FOUND", str(exc), 404) from exc

        rows = self._embedding_repo.list_all()
        points: list[VectorPoint] = []
        if rows:
            texts = [format_for_embedding(r.original_text, model=model, is_query=False) for r in rows]
            vectors = self._backend.encode(texts, model=model)
            for rec, vec in zip(rows, vectors):
                points.append(
                    VectorPoint(
                        point_id=rec.embedding_id,
                        vector=vec,
                        payload={
                            "record_id": rec.record_id,
                            "content_type": rec.content_type,
                            "document_id": rec.document_id,
                            "chunk_id": rec.chunk_id,
                            "language": rec.language,
                            "domain": rec.domain,
                            "source_type": rec.source_type,
                            "validation_status": rec.validation_status,
                            "embedding_model": model.model_id,
                            "embedding_version": model.version,
                        },
                    )
                )

        # Safe rebuild: encode all vectors first before recreating collection
        if request.recreate_collection:
            self._vector_repo.recreate_collection(model.embedding_dimension)
        else:
            self._vector_repo.ensure_collection(model.embedding_dimension)

        if points:
            self._vector_repo.upsert_points(points)

        return IndexRebuildResponse(
            status="rebuilt",
            collection_name=self._settings.qdrant_collection,
            model_id=model.model_id,
            embedding_dimension=model.embedding_dimension,
            reindexed_count=len(points),
        )

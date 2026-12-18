"""Embedding generation service with local SentenceTransformer backend and idempotent storage."""

from abc import ABC, abstractmethod
import hashlib
import importlib.util
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.models import (
    ClaimRecord,
    DocumentChunkRecord,
    EmbeddingRecord,
    EvidenceRecord,
)
from app.infrastructure.vector_store.vector_repository import VectorPoint, VectorRepository
from app.repositories.embedding_repository import (
    EmbeddingRepository,
    embedding_record_to_schema,
)
from app.schemas.nlp.embedding import (
    EmbeddingGenerateItem,
    EmbeddingGenerateRequest,
    EmbeddingGenerateResponse,
    EmbeddingModelInfo,
)
from app.services.embeddings.batch_processor import iter_batches
from app.services.embeddings.model_registry import EmbeddingModelRegistry
from app.services.embeddings.text_preprocessor import format_for_embedding


class EmbeddingServiceError(Exception):
    """Structured error raised by EmbeddingService."""

    def __init__(self, error_code: str, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.error_code = error_code
        self.detail = detail
        self.status_code = status_code


class EmbeddingBackend(ABC):
    """Abstract vector encoder backend."""

    @abstractmethod
    def encode(self, texts: list[str], model: EmbeddingModelInfo) -> list[list[float]]:
        """Encode formatted texts into float vectors of length model.embedding_dimension."""


class SentenceTransformerBackend(EmbeddingBackend):
    """Local SentenceTransformer backend (never silently falls back to English-only models)."""

    def __init__(self) -> None:
        self._loaded: dict[str, object] = {}

    def encode(self, texts: list[str], model: EmbeddingModelInfo) -> list[list[float]]:
        if importlib.util.find_spec("sentence_transformers") is None:
            raise EmbeddingServiceError(
                "EMBEDDING_MODEL_UNAVAILABLE",
                (
                    f"sentence-transformers is not installed; cannot run local model '{model.model_name}'. "
                    "Install sentence-transformers>=3.0.0 or configure an injected EmbeddingBackend."
                ),
                status_code=503,
            )

        from sentence_transformers import SentenceTransformer

        target = model.local_model_path or model.model_name
        if target not in self._loaded:
            self._loaded[target] = SentenceTransformer(target)
        st_model = self._loaded[target]
        vectors = st_model.encode(texts, normalize_embeddings=model.normalize_embeddings)
        return [vec.tolist() for vec in vectors]


class EmbeddingService:
    """Orchestrates text preprocessing, batch embedding, relational persistence, and Qdrant indexing."""

    def __init__(
        self,
        settings: Settings,
        db: Session,
        backend: EmbeddingBackend | None = None,
        registry: EmbeddingModelRegistry | None = None,
        vector_repo: VectorRepository | None = None,
    ) -> None:
        self._settings = settings
        self._db = db
        self._backend = backend or SentenceTransformerBackend()
        self._registry = registry or EmbeddingModelRegistry()
        self._repo = EmbeddingRepository(db)
        self._vector_repo = vector_repo

    def list_models(self):
        return self._registry.list_models()

    def _collect_items_from_document(self, request: EmbeddingGenerateRequest) -> list[EmbeddingGenerateItem]:
        items = list(request.items)
        if not request.document_id:
            return items

        doc_id = request.document_id
        ctypes = set(request.content_types)

        if "chunk" in ctypes:
            chunks = self._db.execute(
                select(DocumentChunkRecord).where(DocumentChunkRecord.document_id == doc_id)
            ).scalars().all()
            for c in chunks:
                items.append(
                    EmbeddingGenerateItem(
                        record_id=c.chunk_id,
                        content_type="chunk",
                        text=c.text,
                        document_id=c.document_id,
                        chunk_id=c.chunk_id,
                        language=c.language,
                        source_type=c.source_type,
                        validation_status=c.validation_status,
                        provenance={"page": c.page, "section": c.section},
                    )
                )

        if "claim" in ctypes:
            claims = self._db.execute(
                select(ClaimRecord).where(ClaimRecord.document_id == doc_id)
            ).scalars().all()
            for cl in claims:
                items.append(
                    EmbeddingGenerateItem(
                        record_id=cl.claim_id,
                        content_type="claim",
                        text=cl.claim_text,
                        document_id=cl.document_id,
                        chunk_id=cl.chunk_id,
                        language="unknown",
                        source_type=cl.source_type,
                        validation_status=cl.review_status,
                        provenance={"claim_type": cl.claim_type, "verification_status": cl.verification_status},
                    )
                )

        if "evidence" in ctypes:
            evidences = self._db.execute(
                select(EvidenceRecord).where(EvidenceRecord.document_id == doc_id)
            ).scalars().all()
            for ev in evidences:
                items.append(
                    EmbeddingGenerateItem(
                        record_id=ev.evidence_id,
                        content_type="evidence",
                        text=ev.quote_text,
                        document_id=ev.document_id,
                        chunk_id=ev.chunk_id,
                        language="unknown",
                        source_type=ev.source_type,
                        validation_status="unvalidated",
                        provenance={"page_number": ev.page_number, "section": ev.section},
                    )
                )
        return items

    def generate(self, request: EmbeddingGenerateRequest) -> EmbeddingGenerateResponse:
        try:
            model = self._registry.get(request.model_id or self._settings.embedding_default_model_id)
        except KeyError as exc:
            raise EmbeddingServiceError("MODEL_NOT_FOUND", str(exc), 404) from exc

        items = self._collect_items_from_document(request)
        if not items:
            raise EmbeddingServiceError("NO_ITEMS_TO_EMBED", "No items or document records found to embed.", 400)

        persisted_records: list[EmbeddingRecord] = []
        to_embed: list[tuple[EmbeddingGenerateItem, str, str]] = []
        duplicates_skipped = 0

        for item in items:
            formatted = format_for_embedding(item.text, model=model, is_query=False)
            text_hash = hashlib.sha256(item.text.encode("utf-8")).hexdigest()
            idem_key = hashlib.sha256(
                f"{item.record_id}|{item.content_type}|{model.model_id}|{model.version}|{text_hash}".encode("utf-8")
            ).hexdigest()

            existing = self._repo.get_by_idempotency_key(idem_key)
            if existing is not None:
                duplicates_skipped += 1
                persisted_records.append(existing)
            else:
                to_embed.append((item, formatted, idem_key))

        indexed_count = 0
        if to_embed:
            if request.index_to_qdrant and self._vector_repo is not None:
                self._vector_repo.ensure_collection(model.embedding_dimension)

            for batch in iter_batches(to_embed, self._settings.embedding_batch_size):
                vectors = self._backend.encode([entry[1] for entry in batch], model=model)
                qdrant_points: list[VectorPoint] = []

                for (item, formatted, idem_key), vec in zip(batch, vectors):
                    if len(vec) != model.embedding_dimension:
                        raise EmbeddingServiceError(
                            "VECTOR_DIMENSION_MISMATCH",
                            f"Expected dimension {model.embedding_dimension}, got {len(vec)}.",
                            status_code=500,
                        )
                    rec = EmbeddingRecord(
                        embedding_id=f"EMB-{uuid.uuid4().hex[:12].upper()}",
                        idempotency_key=idem_key,
                        record_id=item.record_id,
                        content_type=item.content_type,
                        document_id=item.document_id,
                        chunk_id=item.chunk_id,
                        original_text=item.text,
                        embedding_input_text=formatted,
                        language=item.language,
                        domain=item.domain,
                        source_type=item.source_type,
                        validation_status=item.validation_status,
                        model_id=model.model_id,
                        model_version=model.version,
                        embedding_dimension=model.embedding_dimension,
                        vector_status="indexed" if (request.index_to_qdrant and self._vector_repo is not None) else "pending",
                        provenance_json=item.provenance,
                    )
                    saved, _ = self._repo.upsert_idempotent(rec)
                    persisted_records.append(saved)

                    qdrant_points.append(
                        VectorPoint(
                            point_id=saved.embedding_id,
                            vector=vec,
                            payload={
                                "record_id": saved.record_id,
                                "content_type": saved.content_type,
                                "document_id": saved.document_id,
                                "chunk_id": saved.chunk_id,
                                "language": saved.language,
                                "domain": saved.domain,
                                "source_type": saved.source_type,
                                "validation_status": saved.validation_status,
                                "embedding_model": model.model_id,
                                "embedding_version": model.version,
                            },
                        )
                    )

                if request.index_to_qdrant and self._vector_repo is not None and qdrant_points:
                    self._vector_repo.upsert_points(qdrant_points)
                    indexed_count += len(qdrant_points)

            self._db.commit()

        return EmbeddingGenerateResponse(
            model_id=model.model_id,
            model_version=model.version,
            embedding_dimension=model.embedding_dimension,
            total_requested=len(items),
            newly_created=len(to_embed),
            duplicates_skipped=duplicates_skipped,
            indexed_to_qdrant=indexed_count,
            records=[embedding_record_to_schema(r) for r in persisted_records],
        )

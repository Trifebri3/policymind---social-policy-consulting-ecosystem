"""Knowledge Base publishing, statistics, review queue, and sync monitoring service."""

from collections import Counter
from datetime import UTC, datetime
from typing import Any
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.models import (
    ClaimRecord,
    DocumentRecord,
    EntityRecord,
    EvidenceRecord,
    KnowledgeAuditRecord,
    KnowledgeItemRecord,
    OutboxEventRecord,
    RelationRecord,
)
from app.infrastructure.messaging.outbox_worker import OutboxWorker
from app.infrastructure.vector_store.vector_repository import VectorRepository
from app.schemas.nlp.embedding import EmbeddingModelInfo
from app.schemas.nlp.knowledge import (
    KnowledgeItemSchema,
    KnowledgePublishRequest,
    KnowledgePublishResponse,
    KnowledgeStatisticsResponse,
    OutboxEventSchema,
    ReviewQueueItem,
    ReviewQueueResponse,
    SyncStatusResponse,
)
from app.services.embeddings.embedding_service import EmbeddingBackend
from app.services.graph.graph_repository import GraphRepository
from app.services.graph.node_registry import NodeRegistry
from app.services.knowledge_base.governance_service import check_publication_eligibility


class KnowledgeServiceError(Exception):
    """Structured error raised by KnowledgeService."""

    def __init__(self, error_code: str, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.error_code = error_code
        self.detail = detail
        self.status_code = status_code


def _to_schema(rec: KnowledgeItemRecord) -> KnowledgeItemSchema:
    return KnowledgeItemSchema(
        knowledge_id=rec.knowledge_id,
        source_record_id=rec.source_record_id,
        item_type=rec.item_type,
        canonical_name=rec.canonical_name,
        description=rec.description,
        domain=rec.domain,
        knowledge_layer=rec.knowledge_layer,  # type: ignore[arg-type]
        source_type=rec.source_type,
        extraction_status=rec.extraction_status,
        review_status=rec.review_status,
        verification_status=rec.verification_status,
        publication_status=rec.publication_status,  # type: ignore[arg-type]
        synchronization_status=rec.synchronization_status,  # type: ignore[arg-type]
        provenance=dict(rec.provenance_json or {}),
        reviewer_id=rec.reviewer_id,
        reviewed_at=rec.reviewed_at,
        published_at=rec.published_at,
        created_at=rec.created_at,
        updated_at=rec.updated_at,
    )


class KnowledgeService:
    """Coordinates 4-layer Knowledge Base governance, publishing, and outbox sync."""

    def __init__(
        self,
        settings: Settings,
        db: Session,
        graph_repo: GraphRepository,
        vector_repo: VectorRepository | None = None,
        embedding_backend: EmbeddingBackend | None = None,
        embedding_model: EmbeddingModelInfo | None = None,
    ) -> None:
        self._settings = settings
        self._db = db
        self._graph_repo = graph_repo
        self._node_reg = NodeRegistry()
        self._worker = OutboxWorker(
            db=db,
            graph_repo=graph_repo,
            vector_repo=vector_repo,
            embedding_backend=embedding_backend,
            embedding_model=embedding_model,
        )

    def _load_source_record(self, source_record_id: str, item_type: str) -> dict[str, Any]:
        if item_type == "entity":
            rec = self._db.execute(
                select(EntityRecord).where(EntityRecord.entity_id == source_record_id)
            ).scalar_one_or_none()
            if rec is None:
                raise KnowledgeServiceError("SOURCE_NOT_FOUND", f"Entity '{source_record_id}' not found.", 404)
            return {
                "canonical_name": rec.normalized_name,
                "description": rec.text,
                "source_type": rec.source_type,
                "review_status": rec.validation_status,
                "verification_status": "unverified",
                "node_type": self._node_reg.map_entity_type(rec.entity_type),
                "provenance": {"document_id": rec.document_id, "chunk_id": rec.chunk_id},
                "payload": {"document_id": rec.document_id, "language": rec.language, "node_type": self._node_reg.map_entity_type(rec.entity_type)},
            }

        if item_type == "relation":
            rec = self._db.execute(
                select(RelationRecord).where(RelationRecord.relation_id == source_record_id)
            ).scalar_one_or_none()
            if rec is None:
                raise KnowledgeServiceError("SOURCE_NOT_FOUND", f"Relation '{source_record_id}' not found.", 404)
            return {
                "canonical_name": f"{rec.subject_text} {rec.predicate} {rec.object_text}",
                "description": rec.evidence_text,
                "source_type": rec.source_type,
                "review_status": rec.validation_status,
                "verification_status": "unverified",
                "node_type": "Relation",
                "provenance": {"document_id": rec.document_id, "chunk_id": rec.chunk_id},
                "payload": {
                    "document_id": rec.document_id,
                    "subject_entity_id": rec.subject_entity_id,
                    "subject_text": rec.subject_text,
                    "subject_node_type": self._node_reg.map_entity_type(rec.subject_type),
                    "object_entity_id": rec.object_entity_id,
                    "object_text": rec.object_text,
                    "object_node_type": self._node_reg.map_entity_type(rec.object_type),
                    "predicate": rec.predicate,
                    "causal_status": rec.causal_status,
                    "language": rec.language,
                },
            }

        if item_type == "claim":
            rec = self._db.execute(
                select(ClaimRecord).where(ClaimRecord.claim_id == source_record_id)
            ).scalar_one_or_none()
            if rec is None:
                raise KnowledgeServiceError("SOURCE_NOT_FOUND", f"Claim '{source_record_id}' not found.", 404)
            return {
                "canonical_name": rec.normalized_claim[:250],
                "description": rec.claim_text,
                "source_type": rec.source_type,
                "review_status": rec.review_status,
                "verification_status": rec.verification_status,
                "node_type": "Claim",
                "provenance": {"document_id": rec.document_id, "chunk_id": rec.chunk_id},
                "payload": {"document_id": rec.document_id, "node_type": "Claim"},
            }

        if item_type == "evidence":
            rec = self._db.execute(
                select(EvidenceRecord).where(EvidenceRecord.evidence_id == source_record_id)
            ).scalar_one_or_none()
            if rec is None:
                raise KnowledgeServiceError("SOURCE_NOT_FOUND", f"Evidence '{source_record_id}' not found.", 404)
            return {
                "canonical_name": rec.quote_text[:250],
                "description": rec.quote_text,
                "source_type": rec.source_type,
                "review_status": "reviewed",
                "verification_status": "unverified",
                "node_type": "Evidence",
                "provenance": {"document_id": rec.document_id, "chunk_id": rec.chunk_id},
                "payload": {"document_id": rec.document_id, "node_type": "Evidence"},
            }

        if item_type == "document":
            rec = self._db.execute(
                select(DocumentRecord).where(DocumentRecord.document_id == source_record_id)
            ).scalar_one_or_none()
            if rec is None:
                raise KnowledgeServiceError("SOURCE_NOT_FOUND", f"Document '{source_record_id}' not found.", 404)
            return {
                "canonical_name": rec.filename or rec.document_id,
                "description": rec.normalized_text[:500],
                "source_type": rec.source_type,
                "review_status": "reviewed",
                "verification_status": "unverified",
                "node_type": "Document",
                "provenance": {"document_id": rec.document_id, "sha256": rec.sha256},
                "payload": {"document_id": rec.document_id, "language": rec.language, "node_type": "Document"},
            }

        raise KnowledgeServiceError("UNSUPPORTED_ITEM_TYPE", f"Unsupported item_type '{item_type}'.", 400)

    def publish(self, request: KnowledgePublishRequest) -> KnowledgePublishResponse:
        if self._settings.app_env == "production":
            raise KnowledgeServiceError(
                "AUTHORIZATION_REQUIRED",
                "Knowledge publishing is restricted in production until RBAC authentication is configured.",
                status_code=403,
            )

        src = self._load_source_record(request.source_record_id, request.item_type)
        elig = check_publication_eligibility(
            item_type=request.item_type,
            source_type=src["source_type"],
            review_status=src["review_status"],
            verification_status=src["verification_status"],
            provenance=src["provenance"],
            allow_hypothesis=request.allow_hypothesis,
        )
        if not elig.eligible:
            raise KnowledgeServiceError("PUBLICATION_NOT_ELIGIBLE", elig.reason, status_code=422)

        now = datetime.now(UTC)
        existing = self._db.execute(
            select(KnowledgeItemRecord).where(
                KnowledgeItemRecord.source_record_id == request.source_record_id,
                KnowledgeItemRecord.item_type == request.item_type,
            )
        ).scalar_one_or_none()

        if existing is None:
            item = KnowledgeItemRecord(
                knowledge_id=f"KNW-{uuid.uuid4().hex[:12].upper()}",
                source_record_id=request.source_record_id,
                item_type=request.item_type,
                canonical_name=request.canonical_name or src["canonical_name"],
                description=src["description"],
                domain=request.domain,
                knowledge_layer="trusted_knowledge",
                source_type=src["source_type"],
                extraction_status="extracted",
                review_status=src["review_status"],
                verification_status=src["verification_status"],
                publication_status="published",
                synchronization_status="pending",
                provenance_json=src["provenance"],
                reviewer_id=request.reviewer_id,
                reviewed_at=now,
                published_at=now,
            )
            self._db.add(item)
            self._db.flush()
        else:
            item = existing
            item.knowledge_layer = "trusted_knowledge"
            item.publication_status = "published"
            item.synchronization_status = "pending"
            item.reviewer_id = request.reviewer_id
            item.published_at = now
            self._db.flush()

        outbox_ev = OutboxEventRecord(
            event_id=f"OUT-{uuid.uuid4().hex[:12].upper()}",
            event_type="knowledge.published",
            aggregate_id=item.knowledge_id,
            payload_json=src["payload"],
            status="pending",
        )
        self._db.add(outbox_ev)
        self._db.add(
            KnowledgeAuditRecord(
                audit_id=f"AUD-{uuid.uuid4().hex[:12].upper()}",
                aggregate_id=item.knowledge_id,
                aggregate_type="knowledge_item",
                action="published",
                actor_id=request.reviewer_id,
                previous_state={"knowledge_layer": "reviewed_knowledge"},
                new_state={"knowledge_layer": "trusted_knowledge", "publication_status": "published"},
                note=request.note,
            )
        )
        self._db.commit()
        self._db.refresh(item)
        self._db.refresh(outbox_ev)

        sync_error: str | None = None
        if request.sync_immediately:
            _, sync_error = self._worker.process_event(outbox_ev)
            self._db.refresh(item)

        return KnowledgePublishResponse(
            knowledge_item=_to_schema(item),
            outbox_event_id=outbox_ev.event_id,
            synchronization_status=item.synchronization_status,  # type: ignore[arg-type]
            sync_error=sync_error,
        )

    def get_knowledge_item(self, knowledge_id: str) -> KnowledgeItemSchema:
        rec = self._db.execute(
            select(KnowledgeItemRecord).where(KnowledgeItemRecord.knowledge_id == knowledge_id)
        ).scalar_one_or_none()
        if rec is None:
            raise KnowledgeServiceError("KNOWLEDGE_NOT_FOUND", f"Knowledge item '{knowledge_id}' not found.", 404)
        return _to_schema(rec)

    def get_statistics(self) -> KnowledgeStatisticsResponse:
        items = list(self._db.execute(select(KnowledgeItemRecord)).scalars().all())
        return KnowledgeStatisticsResponse(
            by_layer=dict(Counter(i.knowledge_layer for i in items)),
            by_item_type=dict(Counter(i.item_type for i in items)),
            by_publication_status=dict(Counter(i.publication_status for i in items)),
            by_sync_status=dict(Counter(i.synchronization_status for i in items)),
            raw_documents_count=self._db.execute(select(func.count(DocumentRecord.id))).scalar_one(),
            candidate_entities_count=self._db.execute(select(func.count(EntityRecord.id))).scalar_one(),
            candidate_relations_count=self._db.execute(select(func.count(RelationRecord.id))).scalar_one(),
            candidate_claims_count=self._db.execute(select(func.count(ClaimRecord.id))).scalar_one(),
        )

    def get_review_queue(self, page: int = 1, page_size: int = 20) -> ReviewQueueResponse:
        queue: list[ReviewQueueItem] = []
        for ent in self._db.execute(select(EntityRecord).where(EntityRecord.validation_status == "unvalidated")).scalars().all():
            queue.append(
                ReviewQueueItem(
                    record_id=ent.entity_id,
                    item_type="entity",
                    summary=f"{ent.text} ({ent.entity_type})",
                    review_status=ent.validation_status,
                    verification_status="unverified",
                    source_type=ent.source_type,
                    created_at=ent.created_at,
                )
            )
        for rel in self._db.execute(select(RelationRecord).where(RelationRecord.validation_status == "unvalidated")).scalars().all():
            queue.append(
                ReviewQueueItem(
                    record_id=rel.relation_id,
                    item_type="relation",
                    summary=f"{rel.subject_text} -[{rel.predicate}]-> {rel.object_text}",
                    review_status=rel.validation_status,
                    verification_status="unverified",
                    source_type=rel.source_type,
                    created_at=rel.created_at,
                )
            )
        for clm in self._db.execute(select(ClaimRecord).where(ClaimRecord.review_status == "pending_review")).scalars().all():
            queue.append(
                ReviewQueueItem(
                    record_id=clm.claim_id,
                    item_type="claim",
                    summary=clm.claim_text[:160],
                    review_status=clm.review_status,
                    verification_status=clm.verification_status,
                    source_type=clm.source_type,
                    created_at=clm.created_at,
                )
            )
        queue.sort(key=lambda x: x.created_at, reverse=True)
        total = len(queue)
        start = (page - 1) * page_size
        return ReviewQueueResponse(items=queue[start : start + page_size], total=total, page=page, page_size=page_size)

    def get_sync_status(self) -> SyncStatusResponse:
        events = list(
            self._db.execute(select(OutboxEventRecord).order_by(OutboxEventRecord.id.desc()).limit(50)).scalars().all()
        )
        counts = dict(Counter(e.status for e in events))
        return SyncStatusResponse(
            counts_by_status=counts,
            events=[
                OutboxEventSchema(
                    event_id=e.event_id,
                    event_type=e.event_type,
                    aggregate_id=e.aggregate_id,
                    status=e.status,
                    retry_count=e.retry_count,
                    max_retries=e.max_retries,
                    last_error=e.last_error,
                    created_at=e.created_at,
                    processed_at=e.processed_at,
                )
                for e in events
            ],
        )

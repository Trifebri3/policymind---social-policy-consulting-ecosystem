"""Transactional Outbox Worker for idempotent Neo4j & Qdrant synchronization."""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import KnowledgeAuditRecord, KnowledgeItemRecord, OutboxEventRecord
from app.infrastructure.vector_store.vector_repository import VectorPoint, VectorRepository
from app.schemas.nlp.embedding import EmbeddingModelInfo
from app.schemas.nlp.graph import GraphNodeSchema, GraphRelationshipSchema
from app.services.embeddings.embedding_service import EmbeddingBackend
from app.services.embeddings.text_preprocessor import format_for_embedding
from app.services.graph.graph_repository import GraphRepository


class OutboxWorker:
    """Idempotent consumer synchronizing approved PostgreSQL knowledge to Neo4j and Qdrant."""

    def __init__(
        self,
        db: Session,
        graph_repo: GraphRepository,
        vector_repo: VectorRepository | None = None,
        embedding_backend: EmbeddingBackend | None = None,
        embedding_model: EmbeddingModelInfo | None = None,
    ) -> None:
        self._db = db
        self._graph_repo = graph_repo
        self._vector_repo = vector_repo
        self._embedding_backend = embedding_backend
        self._embedding_model = embedding_model

    def process_event(self, event: OutboxEventRecord) -> tuple[bool, str | None]:
        """Process a single outbox event idempotently; update retry/error state on failure."""
        if event.status == "processed":
            return True, None

        payload = dict(event.payload_json or {})
        item = self._db.execute(
            select(KnowledgeItemRecord).where(KnowledgeItemRecord.knowledge_id == event.aggregate_id)
        ).scalar_one_or_none()

        try:
            if event.event_type == "knowledge.published" and item is not None:
                # 1. Project to Neo4j / GraphRepository
                if item.item_type == "relation":
                    src_node = GraphNodeSchema(
                        id=payload["subject_entity_id"],
                        canonical_name=payload["subject_text"],
                        node_type=payload["subject_node_type"],
                        source_type=item.source_type,
                        validation_status="approved",
                        verification_status=item.verification_status,
                    )
                    tgt_node = GraphNodeSchema(
                        id=payload["object_entity_id"],
                        canonical_name=payload["object_text"],
                        node_type=payload["object_node_type"],
                        source_type=item.source_type,
                        validation_status="approved",
                        verification_status=item.verification_status,
                    )
                    self._graph_repo.upsert_node(src_node)
                    self._graph_repo.upsert_node(tgt_node)
                    self._graph_repo.upsert_relationship(
                        GraphRelationshipSchema(
                            relationship_id=item.source_record_id,
                            source_node_id=src_node.id,
                            target_node_id=tgt_node.id,
                            relationship_type=payload["predicate"],
                            document_id=payload.get("document_id", ""),
                            evidence_id=payload.get("evidence_id"),
                            causal_status=payload.get("causal_status", "association"),
                            validation_status="approved",
                            verification_status=item.verification_status,
                            reviewer_id=item.reviewer_id,
                        )
                    )
                else:
                    node = GraphNodeSchema(
                        id=item.source_record_id,
                        canonical_name=item.canonical_name,
                        description=item.description,
                        node_type=payload.get("node_type", "Entity"),
                        domain=item.domain,
                        source_type=item.source_type,
                        validation_status="approved",
                        verification_status=item.verification_status,
                        publication_status="published",
                    )
                    self._graph_repo.upsert_node(node)

                # 2. Optional Qdrant vector sync if vector_repo + embedding_backend are configured
                if (
                    self._vector_repo is not None
                    and self._embedding_backend is not None
                    and self._embedding_model is not None
                ):
                    text_to_embed = item.description or item.canonical_name
                    formatted = format_for_embedding(text_to_embed, self._embedding_model, is_query=False)
                    vec = self._embedding_backend.encode([formatted], self._embedding_model)[0]
                    self._vector_repo.ensure_collection(self._embedding_model.embedding_dimension)
                    self._vector_repo.upsert_points(
                        [
                            VectorPoint(
                                point_id=item.knowledge_id,
                                vector=vec,
                                payload={
                                    "record_id": item.source_record_id,
                                    "content_type": item.item_type,
                                    "document_id": payload.get("document_id", ""),
                                    "language": payload.get("language", "unknown"),
                                    "domain": item.domain,
                                    "source_type": item.source_type,
                                    "validation_status": "approved",
                                },
                            )
                        ]
                    )

                item.synchronization_status = "synced"

            event.status = "processed"
            event.processed_at = datetime.now(UTC)
            event.last_error = None
            self._db.commit()
            return True, None

        except Exception as exc:
            event.retry_count += 1
            event.last_error = str(exc)
            event.status = "dead_letter" if event.retry_count >= event.max_retries else "failed"
            if item is not None:
                item.synchronization_status = "failed"
            self._db.commit()
            return False, str(exc)

    def process_pending(self, limit: int = 50) -> dict[str, int]:
        """Process all pending and retryable failed outbox events."""
        stmt = (
            select(OutboxEventRecord)
            .where(OutboxEventRecord.status.in_(["pending", "failed"]))
            .where(OutboxEventRecord.retry_count < OutboxEventRecord.max_retries)
            .order_by(OutboxEventRecord.id.asc())
            .limit(limit)
        )
        events = list(self._db.execute(stmt).scalars().all())
        succeeded = 0
        failed = 0
        for ev in events:
            ok, _ = self.process_event(ev)
            if ok:
                succeeded += 1
            else:
                failed += 1
        return {"processed": len(events), "succeeded": succeeded, "failed": failed}

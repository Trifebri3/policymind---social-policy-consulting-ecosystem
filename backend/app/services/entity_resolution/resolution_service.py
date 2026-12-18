"""Entity Resolution service managing candidate persistence, review, and safe merging."""

from datetime import UTC, datetime
import math
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.models import EntityRecord, EntityResolutionRecord, KnowledgeAuditRecord
from app.schemas.nlp.entity_resolution import (
    EntityResolutionCandidateSchema,
    EntityResolutionReviewRequest,
    EntityResolveRequest,
    EntityResolveResponse,
    PaginatedResolutionCandidatesResponse,
)
from app.services.entity_resolution.candidate_matcher import match_entity_candidates


class EntityResolutionError(Exception):
    """Structured error raised by EntityResolutionService."""

    def __init__(self, error_code: str, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.error_code = error_code
        self.detail = detail
        self.status_code = status_code


def _to_schema(rec: EntityResolutionRecord) -> EntityResolutionCandidateSchema:
    return EntityResolutionCandidateSchema(
        resolution_id=rec.resolution_id,
        source_entity_id=rec.source_entity_id,
        target_entity_id=rec.target_entity_id,
        original_surface_form=rec.original_surface_form,
        target_surface_form=rec.target_surface_form,
        canonical_name=rec.canonical_name,
        aliases=list(rec.aliases_json or []),
        entity_type=rec.entity_type,
        matching_method=rec.matching_method,
        matching_score=rec.matching_score,
        resolution_status=rec.resolution_status,  # type: ignore[arg-type]
        requires_human_approval=bool(rec.requires_human_approval),
        reviewer_id=rec.reviewer_id,
        reviewer_note=rec.reviewer_note,
        reviewed_at=rec.reviewed_at,
        created_at=rec.created_at,
    )


class EntityResolutionService:
    """Coordinates entity resolution candidate matching and human-approved merges."""

    def __init__(self, settings: Settings, db: Session) -> None:
        self._settings = settings
        self._db = db

    def resolve(self, request: EntityResolveRequest) -> EntityResolveResponse:
        all_entities = list(self._db.execute(select(EntityRecord)).scalars().all())
        if request.entity_ids:
            id_set = set(request.entity_ids)
            source_entities = [e for e in all_entities if e.entity_id in id_set]
        else:
            source_entities = all_entities

        matches = match_entity_candidates(
            source_entities=source_entities,
            all_entities=all_entities,
            fuzzy_threshold=request.fuzzy_threshold,
            auto_approve_exact=request.auto_approve_exact,
        )

        persisted: list[EntityResolutionCandidateSchema] = []
        auto_merged = 0
        pending = 0

        for m in matches:
            existing = self._db.execute(
                select(EntityResolutionRecord).where(
                    EntityResolutionRecord.source_entity_id == m.source.entity_id,
                    EntityResolutionRecord.target_entity_id == m.target.entity_id,
                )
            ).scalar_one_or_none()
            if existing is not None:
                persisted.append(_to_schema(existing))
                if existing.resolution_status == "merged":
                    auto_merged += 1
                elif existing.resolution_status == "pending_review":
                    pending += 1
                continue

            status = "merged" if (not m.requires_human_approval and m.matching_method == "exact") else "pending_review"
            if status == "merged":
                auto_merged += 1
            else:
                pending += 1

            aliases = list(dict.fromkeys([m.source.text, m.target.text]))
            rec = EntityResolutionRecord(
                resolution_id=f"RES-{uuid.uuid4().hex[:12].upper()}",
                source_entity_id=m.source.entity_id,
                target_entity_id=m.target.entity_id,
                original_surface_form=m.source.text,
                target_surface_form=m.target.text,
                canonical_name=m.canonical_name,
                aliases_json=aliases,
                entity_type=m.source.entity_type,
                matching_method=m.matching_method,
                matching_score=m.matching_score,
                resolution_status=status,
                requires_human_approval=1 if m.requires_human_approval else 0,
            )
            self._db.add(rec)
            self._db.flush()
            persisted.append(_to_schema(rec))

        self._db.commit()
        return EntityResolveResponse(
            evaluated_entities=len(source_entities),
            candidates_found=len(persisted),
            auto_merged=auto_merged,
            pending_review=pending,
            candidates=persisted,
        )

    def list_candidates(
        self,
        page: int = 1,
        page_size: int = 20,
        resolution_status: str | None = None,
    ) -> PaginatedResolutionCandidatesResponse:
        filters = []
        if resolution_status:
            filters.append(EntityResolutionRecord.resolution_status == resolution_status.strip().lower())

        count_stmt = select(func.count(EntityResolutionRecord.id))
        if filters:
            count_stmt = count_stmt.where(*filters)
        total = self._db.execute(count_stmt).scalar_one()
        total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 0

        stmt = select(EntityResolutionRecord)
        if filters:
            stmt = stmt.where(*filters)
        stmt = (
            stmt.order_by(EntityResolutionRecord.created_at.desc(), EntityResolutionRecord.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        rows = self._db.execute(stmt).scalars().all()
        return PaginatedResolutionCandidatesResponse(
            items=[_to_schema(r) for r in rows],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def review_candidate(
        self,
        resolution_id: str,
        payload: EntityResolutionReviewRequest,
    ) -> EntityResolutionCandidateSchema:
        if self._settings.app_env == "production":
            raise EntityResolutionError(
                "AUTHORIZATION_REQUIRED",
                "Entity merge review is disabled in production until RBAC authentication is configured.",
                status_code=403,
            )

        rec = self._db.execute(
            select(EntityResolutionRecord).where(EntityResolutionRecord.resolution_id == resolution_id)
        ).scalar_one_or_none()
        if rec is None:
            raise EntityResolutionError("RESOLUTION_NOT_FOUND", f"Resolution candidate '{resolution_id}' not found.", 404)

        prev_state = {"resolution_status": rec.resolution_status, "canonical_name": rec.canonical_name}
        rec.resolution_status = payload.resolution_status
        rec.reviewer_id = payload.reviewer_id
        rec.reviewer_note = payload.reviewer_note
        rec.reviewed_at = datetime.now(UTC)

        if payload.resolution_status == "merged":
            final_canonical = payload.canonical_name or rec.canonical_name
            rec.canonical_name = final_canonical
            # Update normalized_name on both entities while preserving original surface forms & IDs
            for eid in (rec.source_entity_id, rec.target_entity_id):
                ent = self._db.execute(
                    select(EntityRecord).where(EntityRecord.entity_id == eid)
                ).scalar_one_or_none()
                if ent is not None:
                    ent.normalized_name = final_canonical

        self._db.add(
            KnowledgeAuditRecord(
                audit_id=f"AUD-{uuid.uuid4().hex[:12].upper()}",
                aggregate_id=rec.resolution_id,
                aggregate_type="entity_resolution",
                action=f"entity_{payload.resolution_status}",
                actor_id=payload.reviewer_id,
                previous_state=prev_state,
                new_state={"resolution_status": rec.resolution_status, "canonical_name": rec.canonical_name},
                note=payload.reviewer_note,
            )
        )
        self._db.commit()
        self._db.refresh(rec)
        return _to_schema(rec)

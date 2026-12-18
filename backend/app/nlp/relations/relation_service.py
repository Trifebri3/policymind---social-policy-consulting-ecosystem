"""Service layer for relation extraction, evidence persistence, retrieval, and review."""

import math

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.models import RelationRecord
from app.nlp.preprocessing.language_detector import detect_language
from app.nlp.relations.candidate_generator import generate_candidate_pairs
from app.nlp.relations.evidence_attributor import attribute_evidence
from app.nlp.relations.relation_classifier import (
    StatisticalRelationClassifierInterface,
    XLMRRelationClassifierStub,
)
from app.nlp.relations.relation_patterns import RELATION_PATTERN_VERSION
from app.nlp.relations.relation_registry import RelationRegistry, get_default_relation_registry
from app.nlp.relations.relation_validator import deduplicate_relations, validate_relation
from app.nlp.relations.rule_based_extractor import RuleBasedRelationExtractor
from app.schemas.nlp.relation import (
    ExtractedRelationSchema,
    PaginatedRelationsResponse,
    RelationReviewRequest,
    RelationTypeRegistryResponse,
)
from app.schemas.nlp.relation_result import RelationExtractRequest, RelationExtractionResult


class RelationServiceError(Exception):
    """Structured error raised by RelationService."""

    def __init__(self, error_code: str, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.error_code = error_code
        self.detail = detail
        self.status_code = status_code


def _record_to_schema(rec: RelationRecord) -> ExtractedRelationSchema:
    return ExtractedRelationSchema(
        relation_id=rec.relation_id,
        subject_entity_id=rec.subject_entity_id,
        object_entity_id=rec.object_entity_id,
        subject_text=rec.subject_text,
        object_text=rec.object_text,
        subject_type=rec.subject_type,
        object_type=rec.object_type,
        predicate=rec.predicate,
        normalized_predicate=rec.normalized_predicate,
        document_id=rec.document_id,
        chunk_id=rec.chunk_id,
        sentence_id=rec.sentence_id,
        evidence_text=rec.evidence_text,
        evidence_start_offset=rec.evidence_start_offset,
        evidence_end_offset=rec.evidence_end_offset,
        subject_start_offset=rec.subject_start_offset,
        subject_end_offset=rec.subject_end_offset,
        object_start_offset=rec.object_start_offset,
        object_end_offset=rec.object_end_offset,
        relation_trigger=rec.relation_trigger,
        modality=rec.modality,  # type: ignore[arg-type]
        modality_trigger=rec.modality_trigger,
        negation=bool(rec.negation),
        polarity=rec.polarity,  # type: ignore[arg-type]
        negation_trigger=rec.negation_trigger,
        causal_status=rec.causal_status,  # type: ignore[arg-type]
        language=rec.language,
        extraction_method=rec.extraction_method,
        algorithm_version=rec.algorithm_version,
        confidence=rec.confidence,
        validation_status=rec.validation_status,  # type: ignore[arg-type]
        source_type=rec.source_type,
        reviewer_note=rec.reviewer_note,
        created_at=rec.created_at,
    )


class RelationService:
    """Coordinates Sprint 3D relation extraction, validation, persistence, and review."""

    def __init__(
        self,
        settings: Settings,
        db: Session,
        registry: RelationRegistry | None = None,
        stat_classifier: StatisticalRelationClassifierInterface | None = None,
    ) -> None:
        self._settings = settings
        self._db = db
        self._registry = registry or get_default_relation_registry()
        self._extractor = RuleBasedRelationExtractor()
        self._stat_classifier = stat_classifier or XLMRRelationClassifierStub()

    def get_relation_types(self) -> RelationTypeRegistryResponse:
        return self._registry.to_response()

    def extract_relations(self, request: RelationExtractRequest) -> RelationExtractionResult:
        if not request.text or not request.text.strip():
            raise RelationServiceError("EMPTY_TEXT", "Input text cannot be empty or whitespace-only.", 400)

        resolved_lang = (request.language or detect_language(request.text).language).strip().lower()
        stat_status = self._stat_classifier.status(resolved_lang)
        warnings: list[str] = []
        if not stat_status.get("available") and stat_status.get("limitation"):
            warnings.append(str(stat_status["limitation"]))

        if not request.entities:
            warnings.append("No NER entities provided; relation extraction requires Sprint 3C entity references.")
            return RelationExtractionResult(
                document_id=request.document_id,
                chunk_id=request.chunk_id,
                language=resolved_lang,
                relations=[],
                candidate_count=0,
                statistical_model_status=stat_status,
                algorithm_version=f"rule_based-{RELATION_PATTERN_VERSION}",
                warnings=warnings,
            )

        entities_by_id = {ent.entity_id: ent for ent in request.entities}
        candidates = generate_candidate_pairs(
            text=request.text,
            entities=request.entities,
            registry=self._registry,
            chunk_id=request.chunk_id,
            max_candidates=request.max_candidates,
        )

        extracted: list[ExtractedRelationSchema] = []
        for cand in candidates:
            raw_matches = self._extractor.extract_for_candidate(
                full_text=request.text,
                candidate=cand,
                language=resolved_lang,
            )
            for raw in raw_matches:
                rel = attribute_evidence(
                    raw=raw,
                    document_id=request.document_id,
                    chunk_id=request.chunk_id,
                    language=resolved_lang,
                )
                if validate_relation(rel, request.text, entities_by_id, self._registry):
                    extracted.append(rel)

        deduped = deduplicate_relations(extracted)

        if request.persist and deduped:
            for rel in deduped:
                self._db.add(
                    RelationRecord(
                        relation_id=rel.relation_id,
                        subject_entity_id=rel.subject_entity_id,
                        object_entity_id=rel.object_entity_id,
                        subject_text=rel.subject_text,
                        object_text=rel.object_text,
                        subject_type=rel.subject_type,
                        object_type=rel.object_type,
                        predicate=rel.predicate,
                        normalized_predicate=rel.normalized_predicate,
                        document_id=rel.document_id,
                        chunk_id=rel.chunk_id,
                        sentence_id=rel.sentence_id,
                        evidence_text=rel.evidence_text,
                        evidence_start_offset=rel.evidence_start_offset,
                        evidence_end_offset=rel.evidence_end_offset,
                        subject_start_offset=rel.subject_start_offset,
                        subject_end_offset=rel.subject_end_offset,
                        object_start_offset=rel.object_start_offset,
                        object_end_offset=rel.object_end_offset,
                        relation_trigger=rel.relation_trigger,
                        modality=rel.modality,
                        modality_trigger=rel.modality_trigger,
                        negation=1 if rel.negation else 0,
                        polarity=rel.polarity,
                        negation_trigger=rel.negation_trigger,
                        causal_status=rel.causal_status,
                        language=rel.language,
                        extraction_method=rel.extraction_method,
                        algorithm_version=rel.algorithm_version,
                        confidence=rel.confidence,
                        validation_status="unvalidated",
                        source_type="extracted",
                        created_at=rel.created_at,
                    )
                )
            self._db.commit()

        return RelationExtractionResult(
            document_id=request.document_id,
            chunk_id=request.chunk_id,
            language=resolved_lang,
            relations=deduped,
            candidate_count=len(candidates),
            statistical_model_status=stat_status,
            algorithm_version=f"rule_based-{RELATION_PATTERN_VERSION}",
            warnings=warnings,
        )

    def list_relations(
        self,
        page: int = 1,
        page_size: int = 20,
        document_id: str | None = None,
        predicate: str | None = None,
        causal_status: str | None = None,
        validation_status: str | None = None,
        language: str | None = None,
    ) -> PaginatedRelationsResponse:
        filters = []
        if document_id:
            filters.append(RelationRecord.document_id == document_id)
        if predicate:
            filters.append(RelationRecord.predicate == predicate.strip().upper())
        if causal_status:
            filters.append(RelationRecord.causal_status == causal_status.strip().lower())
        if validation_status:
            filters.append(RelationRecord.validation_status == validation_status.strip().lower())
        if language:
            filters.append(RelationRecord.language == language.strip().lower())

        count_stmt = select(func.count(RelationRecord.id))
        if filters:
            count_stmt = count_stmt.where(*filters)
        total = self._db.execute(count_stmt).scalar_one()
        total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 0

        stmt = select(RelationRecord)
        if filters:
            stmt = stmt.where(*filters)
        stmt = (
            stmt.order_by(RelationRecord.created_at.desc(), RelationRecord.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        rows = self._db.execute(stmt).scalars().all()
        return PaginatedRelationsResponse(
            items=[_record_to_schema(r) for r in rows],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def get_relation(self, relation_id: str) -> ExtractedRelationSchema:
        row = self._db.execute(
            select(RelationRecord).where(RelationRecord.relation_id == relation_id)
        ).scalar_one_or_none()
        if row is None:
            raise RelationServiceError("RELATION_NOT_FOUND", f"Relation '{relation_id}' not found.", 404)
        return _record_to_schema(row)

    def review_relation(self, relation_id: str, payload: RelationReviewRequest) -> ExtractedRelationSchema:
        if self._settings.app_env == "production":
            raise RelationServiceError(
                "AUTHORIZATION_REQUIRED",
                "Relation review is disabled in production until authentication/RBAC is configured.",
                status_code=403,
            )

        row = self._db.execute(
            select(RelationRecord).where(RelationRecord.relation_id == relation_id)
        ).scalar_one_or_none()
        if row is None:
            raise RelationServiceError("RELATION_NOT_FOUND", f"Relation '{relation_id}' not found.", 404)

        row.validation_status = payload.validation_status
        if payload.causal_status is not None:
            row.causal_status = payload.causal_status
        row.reviewer_note = payload.reviewer_note
        self._db.commit()
        self._db.refresh(row)
        return _record_to_schema(row)

"""Rule-based relation extractor with modality, negation, and causal-status classification."""

from dataclasses import dataclass

from app.nlp.relations.candidate_generator import RelationCandidatePair
from app.nlp.relations.modality_detector import ModalityResult, detect_modality
from app.nlp.relations.negation_detector import NegationResult, detect_negation
from app.nlp.relations.relation_patterns import RELATION_PATTERN_RULES
from app.schemas.nlp.relation import CausalStatus

_ASSOCIATION_PREDICATES = {
    "ASSOCIATED_WITH",
    "ALIGNED_WITH",
    "LOCATED_IN",
    "DEPENDS_ON",
    "IMPLEMENTED_BY",
    "TARGETS",
    "SUPPORTED_BY",
}


@dataclass(frozen=True)
class RawRelationMatch:
    """Raw extracted relation before evidence attribution and validation."""

    candidate: RelationCandidatePair
    predicate: str
    relation_trigger: str
    rule_id: str
    modality: ModalityResult
    negation: NegationResult
    causal_status: CausalStatus


class RuleBasedRelationExtractor:
    """Deterministic pattern-based relation extractor for Indonesian and English."""

    def extract_for_candidate(
        self,
        full_text: str,
        candidate: RelationCandidatePair,
        language: str = "unknown",
    ) -> list[RawRelationMatch]:
        """Evaluate a candidate entity pair against syntactic relation patterns."""
        subj = candidate.subject
        obj = candidate.object

        # Determine text bridge between the two entities in surface order
        if subj.end_offset <= obj.start_offset:
            is_reverse = False
            bridge = full_text[subj.end_offset : obj.start_offset]
        elif obj.end_offset <= subj.start_offset:
            is_reverse = True
            bridge = full_text[obj.end_offset : subj.start_offset]
        else:
            return []

        # Avoid matching across overly long unrelated clauses (> 160 chars)
        if len(bridge) > 160 or not bridge.strip():
            return []

        matches: list[RawRelationMatch] = []
        matched_predicates: set[str] = set()

        for rule in RELATION_PATTERN_RULES:
            if rule.expect_reverse_order != is_reverse:
                continue
            if rule.predicate not in candidate.compatible_predicates:
                continue
            if language in {"id", "en"} and rule.language != language:
                continue

            m = rule.pattern.search(bridge)
            if not m:
                continue

            modality = detect_modality(bridge)
            negation = detect_negation(bridge, is_uncertain_modality=(modality.modality == "uncertain"))

            predicate = rule.predicate
            # Downgrade direct CAUSES to MAY_CONTRIBUTE_TO when tentative modality is present
            if predicate == "CAUSES" and modality.modality in {"possible", "uncertain"}:
                predicate = "MAY_CONTRIBUTE_TO"

            if predicate in matched_predicates:
                continue
            matched_predicates.add(predicate)

            if predicate in _ASSOCIATION_PREDICATES:
                causal_status: CausalStatus = "association"
            elif negation.negation:
                # Negated causal claim must not be promoted as an active causal claim
                causal_status = "association"
            else:
                causal_status = "reported_causal_claim"

            matches.append(
                RawRelationMatch(
                    candidate=candidate,
                    predicate=predicate,
                    relation_trigger=m.group(0),
                    rule_id=rule.rule_id,
                    modality=modality,
                    negation=negation,
                    causal_status=causal_status,
                )
            )

        return matches

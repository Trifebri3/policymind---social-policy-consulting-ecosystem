"""Transparent rule-based factor role classification (never equating depth with root cause)."""

from dataclasses import dataclass
import re

from app.schemas.nlp.root_cause import FactorRole
from app.services.root_cause.graph_retriever import UpstreamCandidateData

_SYMPTOM_RE = re.compile(
    r"\b(?:harga\s+(?:naik|tinggi|melonjak)|meningkatnya\s+harga|kelangkaan|shortage|price\s+spike|declining|penurunan)\b",
    re.IGNORECASE,
)
_STRUCTURAL_RE = re.compile(
    r"\b(?:infrastruktur|infrastructure|kelembagaan|institutional|koordinasi|regulasi|governance|struktur|structural|logistik|logistics|akses\s+sumber\s+daya)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class FactorClassificationResult:
    factor_role: FactorRole
    classification_method: str
    classification_rationale: str
    supporting_relation_ids: list[str]
    validation_status: str


def classify_factor_role(candidate: UpstreamCandidateData) -> FactorClassificationResult:
    """Classify a candidate factor as symptom, intermediate_factor, structural_driver_candidate, etc."""
    node = candidate.node
    rels = candidate.relationships
    rel_ids = [r.relationship_id for r in rels]
    rel_types = {r.relationship_type for r in rels}
    causal_statuses = {r.causal_status for r in rels}
    has_evidence = any(r.evidence_id for r in rels)

    # 1. Validated causal factor ONLY when expert-validated and verified
    if "expert_validated" in causal_statuses and node.verification_status == "verified":
        return FactorClassificationResult(
            factor_role="validated_causal_factor",
            classification_method="rule_based",
            classification_rationale="Factor has expert_validated causal_status and verified node status.",
            supporting_relation_ids=rel_ids,
            validation_status=node.validation_status,
        )

    # 2. Pure association without causal/impact semantics -> unknown (never force causal role)
    if rel_types == {"ASSOCIATED_WITH"}:
        return FactorClassificationResult(
            factor_role="unknown",
            classification_method="rule_based",
            classification_rationale="Connected only via ASSOCIATED_WITH; association does not establish a causal role.",
            supporting_relation_ids=rel_ids,
            validation_status=node.validation_status,
        )

    # 3. Structural driver candidate based on institutional/structural terminology or policy/program role
    if _STRUCTURAL_RE.search(node.canonical_name) or node.node_type in {"Policy", "Program", "Entity"}:
        return FactorClassificationResult(
            factor_role="structural_driver_candidate",
            classification_method="rule_based",
            classification_rationale="Factor exhibits institutional, policy, or structural infrastructure terminology.",
            supporting_relation_ids=rel_ids,
            validation_status=node.validation_status,
        )

    # 4. Symptom (manifestation / impact at hop 1)
    if node.node_type == "Impact" or (_SYMPTOM_RE.search(node.canonical_name) and candidate.min_hop == 1):
        return FactorClassificationResult(
            factor_role="symptom",
            classification_method="rule_based",
            classification_rationale="Impact or observable manifestation directly adjacent to the target issue.",
            supporting_relation_ids=rel_ids,
            validation_status=node.validation_status,
        )

    # 5. Root-cause hypothesis (Cause node with causal claim & evidence, not yet expert-validated)
    if node.node_type == "Cause" and candidate.min_hop >= 2 and has_evidence:
        return FactorClassificationResult(
            factor_role="root_cause_hypothesis",
            classification_method="rule_based",
            classification_rationale="Upstream Cause node with reported causal/contribution evidence; remains an unvalidated hypothesis.",
            supporting_relation_ids=rel_ids,
            validation_status=node.validation_status,
        )

    # 6. Intermediate factor
    if rel_types & {"CAUSES", "MAY_CONTRIBUTE_TO", "AFFECTS", "EXACERBATES"}:
        return FactorClassificationResult(
            factor_role="intermediate_factor",
            classification_method="rule_based",
            classification_rationale="Factor participates in a contributing or affecting pathway toward the target issue.",
            supporting_relation_ids=rel_ids,
            validation_status=node.validation_status,
        )

    if node.node_type == "Issue":
        return FactorClassificationResult(
            factor_role="issue",
            classification_method="rule_based",
            classification_rationale="Node represents a related development issue.",
            supporting_relation_ids=rel_ids,
            validation_status=node.validation_status,
        )

    return FactorClassificationResult(
        factor_role="unknown",
        classification_method="rule_based",
        classification_rationale="Insufficient semantic cues to classify factor role reliably.",
        supporting_relation_ids=rel_ids,
        validation_status=node.validation_status,
    )

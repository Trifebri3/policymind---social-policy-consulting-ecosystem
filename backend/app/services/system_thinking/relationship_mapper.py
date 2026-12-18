"""Causal relationship mapping between normalized system variables."""

import uuid

from app.schemas.nlp.graph import GraphRelationshipSchema
from app.schemas.nlp.system_thinking import (
    CausalRelationshipSchema,
    RelationshipEpistemicType,
    SystemVariableSchema,
)
from app.services.system_thinking.delay_assessor import assess_delay
from app.services.system_thinking.polarity_assessor import assess_relationship_polarity

SYSTEM_THINKING_ALGORITHM_VERSION = "st-cld-5b-v1.0"


def _map_epistemic_type(rel: GraphRelationshipSchema) -> RelationshipEpistemicType:
    if rel.relationship_type == "ASSOCIATED_WITH" or rel.causal_status == "association":
        return "association_only"
    if rel.causal_status == "expert_validated":
        return "expert_validated"
    if rel.causal_status == "reported_causal_claim":
        return "reported_causal_claim"
    if rel.causal_status == "mechanism_hypothesis":
        return "causal_hypothesis"
    return "unknown"


def map_graph_relationships_to_variables(
    *,
    analysis_id: str,
    variables: list[SystemVariableSchema],
    graph_relationships: list[GraphRelationshipSchema],
) -> list[CausalRelationshipSchema]:
    """Map Knowledge Graph relationships onto normalized SystemVariable pairs."""
    node_to_var: dict[str, SystemVariableSchema] = {}
    for var in variables:
        for nid in var.source_node_ids:
            node_to_var[nid] = var

    mapped: list[CausalRelationshipSchema] = []
    seen_pairs: set[tuple[str, str, str]] = set()

    for rel in graph_relationships:
        src_var = node_to_var.get(rel.source_node_id)
        tgt_var = node_to_var.get(rel.target_node_id)
        if src_var is None or tgt_var is None or src_var.variable_id == tgt_var.variable_id:
            continue

        epistemic_type = _map_epistemic_type(rel)
        pair_key = (src_var.variable_id, tgt_var.variable_id, epistemic_type)
        if pair_key in seen_pairs:
            continue
        seen_pairs.add(pair_key)

        mech_text = rel.source_quote or f"{src_var.display_name} {rel.relationship_type.lower()} {tgt_var.display_name}."
        pol = assess_relationship_polarity(
            mechanism_text=mech_text,
            relationship_type=epistemic_type,
            graph_relation_type=rel.relationship_type,
        )
        rel_id = f"SREL-{uuid.uuid4().hex[:10].upper()}"
        delay = assess_delay(
            relationship_id=rel_id,
            text=mech_text,
            source_id=rel.evidence_id or rel.document_id,
        )

        mapped.append(
            CausalRelationshipSchema(
                relationship_id=rel_id,
                analysis_id=analysis_id,
                version_number=1,
                source_variable_id=src_var.variable_id,
                target_variable_id=tgt_var.variable_id,
                relationship_type=epistemic_type,
                polarity=pol.polarity,
                polarity_rationale=pol.rationale,
                mechanism_description=mech_text,
                delay=delay,
                claim_ids=[rel.claim_id] if rel.claim_id else [],
                evidence_ids=[rel.evidence_id] if rel.evidence_id else [],
                contradicting_evidence_ids=[],
                source_document_ids=[rel.document_id] if rel.document_id else [],
                source_spans=[],
                assumptions=[
                    "Qualitative conceptual link derived from Knowledge Graph; not an empirical causal proof."
                ],
                extraction_method="graph_relationship_mapping",
                algorithm_version=SYSTEM_THINKING_ALGORITHM_VERSION,
                source_type=src_var.source_type,
                validation_status="draft",
                review_status="pending_review",
            )
        )
    return mapped

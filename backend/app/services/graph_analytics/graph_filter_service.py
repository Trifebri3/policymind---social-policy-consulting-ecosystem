"""Service-layer graph filtering enforcing decision-support vs exploration governance."""

from app.schemas.nlp.graph import GraphNodeSchema, GraphRelationshipSchema
from app.schemas.nlp.graph_traversal import GraphFilterSpec

APPROVED_VALIDATION_STATUSES = {"approved", "reviewed", "verified", "expert_validated"}


def node_matches_filter(node: GraphNodeSchema, spec: GraphFilterSpec) -> bool:
    """Check whether a node satisfies governance and contextual filters."""
    if spec.source_type:
        if node.source_type not in spec.source_type:
            return False
    elif node.source_type == "synthetic":
        return False

    if spec.validation_status:
        if node.validation_status not in spec.validation_status:
            return False
    elif spec.mode == "decision_support":
        if node.validation_status not in APPROVED_VALIDATION_STATUSES:
            return False

    if spec.verification_status and node.verification_status not in spec.verification_status:
        return False
    if spec.domains and (node.domain is None or node.domain not in spec.domains):
        return False
    if spec.node_types and node.node_type not in spec.node_types:
        return False
    return True


def relationship_matches_filter(rel: GraphRelationshipSchema, spec: GraphFilterSpec) -> bool:
    """Check whether a relationship satisfies governance, evidence, temporal, and geographic filters."""
    if spec.validation_status:
        if rel.validation_status not in spec.validation_status:
            return False
    elif spec.mode == "decision_support":
        if rel.validation_status not in APPROVED_VALIDATION_STATUSES:
            return False

    if spec.verification_status and rel.verification_status not in spec.verification_status:
        return False
    if spec.relationship_types and rel.relationship_type not in spec.relationship_types:
        return False
    if spec.has_evidence is True and not rel.evidence_id:
        return False
    if spec.has_evidence is False and rel.evidence_id:
        return False
    if spec.geographic_scope:
        if not rel.geographic_scope or spec.geographic_scope.lower() not in rel.geographic_scope.lower():
            return False
    if spec.temporal_scope:
        if not rel.temporal_scope or spec.temporal_scope.lower() not in rel.temporal_scope.lower():
            return False
    return True

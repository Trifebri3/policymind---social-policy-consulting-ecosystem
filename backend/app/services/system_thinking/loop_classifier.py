"""Feedback loop classifier (reinforcing, balancing, unclassified)."""

import uuid

from app.schemas.nlp.system_thinking import (
    CausalRelationshipSchema,
    FeedbackLoopSchema,
    LoopType,
    SystemVariableSchema,
)
from app.services.system_thinking.loop_detector import DetectedCycle


def classify_feedback_loops(
    *,
    analysis_id: str,
    cycles: list[DetectedCycle],
    variables: list[SystemVariableSchema],
    relationships: list[CausalRelationshipSchema],
) -> list[FeedbackLoopSchema]:
    """Classify closed cycles into reinforcing, balancing, or unclassified."""
    vars_by_id = {v.variable_id: v for v in variables}
    rels_by_id = {r.relationship_id: r for r in relationships}

    classified: list[FeedbackLoopSchema] = []
    for idx, cycle in enumerate(cycles, start=1):
        edges = [rels_by_id[rid] for rid in cycle.relationship_ids if rid in rels_by_id]
        if len(edges) != len(cycle.relationship_ids):
            continue  # Skip invalid edge references

        has_unknown = any(e.polarity == "unknown" for e in edges)
        has_assoc = any(e.relationship_type == "association_only" for e in edges)
        neg_count = sum(1 for e in edges if e.polarity == "negative")

        if has_unknown or has_assoc:
            loop_type: LoopType = "unclassified"
            reason = (
                "Loop contains unknown-polarity or association-only edge(s); "
                "cannot be safely classified as reinforcing or balancing."
            )
        elif neg_count % 2 == 0:
            loop_type = "reinforcing"
            reason = f"Closed cycle with even negative-polarity edge count ({neg_count}) indicates a reinforcing loop."
        else:
            loop_type = "balancing"
            reason = f"Closed cycle with odd negative-polarity edge count ({neg_count}) indicates a balancing loop."

        ev_ids: list[str] = []
        edges_with_ev = 0
        for e in edges:
            if e.evidence_ids:
                edges_with_ev += 1
                ev_ids.extend(e.evidence_ids)
        ev_ids = list(dict.fromkeys(ev_ids))

        if edges_with_ev == len(edges):
            coverage = "full"
        elif edges_with_ev > 0:
            coverage = "partial"
        else:
            coverage = "none"

        var_names = [vars_by_id[vid].display_name for vid in cycle.variable_ids[:-1] if vid in vars_by_id]
        label_prefix = "R" if loop_type == "reinforcing" else ("B" if loop_type == "balancing" else "U")
        short_name = f"{label_prefix}{idx}: " + " -> ".join(var_names[:3])
        if len(var_names) > 3:
            short_name += " -> ..."

        classified.append(
            FeedbackLoopSchema(
                loop_id=f"LOOP-{uuid.uuid4().hex[:10].upper()}",
                analysis_id=analysis_id,
                version_number=1,
                name=short_name[:255],
                loop_type=loop_type,
                variable_ids=cycle.variable_ids,
                relationship_ids=cycle.relationship_ids,
                negative_edge_count=neg_count,
                has_unknown_polarity=has_unknown,
                has_association_only=has_assoc,
                evidence_ids=ev_ids,
                evidence_coverage=coverage,  # type: ignore[arg-type]
                explanation=reason,
                validation_status="draft",
                review_status="pending_review",
            )
        )
    return classified

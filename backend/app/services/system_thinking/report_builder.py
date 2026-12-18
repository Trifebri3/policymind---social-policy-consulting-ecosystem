"""System Thinking report and Cytoscape.js diagram builder."""

from datetime import datetime, timezone
from typing import Any

from app.schemas.nlp.system_thinking import (
    CausalRelationshipSchema,
    CytoscapeDiagramResponse,
    CytoscapeEdgeData,
    CytoscapeNodeData,
    FeedbackLoopSchema,
    SystemAssumptionSchema,
    SystemThinkingReportSchema,
    SystemVariableSchema,
    UncertaintyFindingSchema,
)


def build_cytoscape_diagram(
    *,
    analysis_id: str,
    version_number: int,
    variables: list[SystemVariableSchema],
    relationships: list[CausalRelationshipSchema],
    loops: list[FeedbackLoopSchema],
) -> CytoscapeDiagramResponse:
    """Build Cytoscape.js-compatible diagram payload with non-color-only legend metadata."""
    nodes = [
        CytoscapeNodeData(
            data={
                "id": v.variable_id,
                "label": v.display_name,
                "type": v.variable_type,
                "domain": v.domain,
                "validation_status": v.validation_status,
            }
        )
        for v in variables
    ]
    edges = [
        CytoscapeEdgeData(
            data={
                "id": r.relationship_id,
                "source": r.source_variable_id,
                "target": r.target_variable_id,
                "polarity": r.polarity,
                "polarity_symbol": "+" if r.polarity == "positive" else ("-" if r.polarity == "negative" else "?"),
                "relationship_type": r.relationship_type,
                "line_style": (
                    "solid"
                    if r.validation_status == "expert_validated"
                    else ("dotted" if r.relationship_type == "association_only" else "dashed")
                ),
                "validation_status": r.validation_status,
            }
        )
        for r in relationships
    ]
    loop_summaries = [
        {
            "loop_id": lp.loop_id,
            "name": lp.name,
            "loop_type": lp.loop_type,
            "variable_ids": lp.variable_ids,
            "relationship_ids": lp.relationship_ids,
            "validation_status": lp.validation_status,
        }
        for lp in loops
    ]
    legend = {
        "polarity": {
            "positive": {"symbol": "+", "label": "Same-direction change (Positive)"},
            "negative": {"symbol": "-", "label": "Opposite-direction change (Negative)"},
            "unknown": {"symbol": "?", "label": "Polarity unknown / unverified"},
        },
        "relationship_types": {
            "expert_validated": {"line_style": "solid", "label": "Expert-validated causal link"},
            "reported_causal_claim": {"line_style": "dashed", "label": "Reported causal claim"},
            "causal_hypothesis": {"line_style": "dashed", "label": "Causal hypothesis"},
            "association_only": {"line_style": "dotted", "label": "Association only (non-causal)"},
        },
        "loop_types": {
            "reinforcing": {"badge": "R", "label": "Reinforcing loop (even negative edges)"},
            "balancing": {"badge": "B", "label": "Balancing loop (odd negative edges)"},
            "unclassified": {"badge": "U", "label": "Unclassified loop (unknown/association edges)"},
        },
    }
    return CytoscapeDiagramResponse(
        analysis_id=analysis_id,
        version_number=version_number,
        nodes=nodes,
        edges=edges,
        loops=loop_summaries,
        legend=legend,
    )


def build_system_thinking_report(
    *,
    analysis_id: str,
    version_number: int,
    target_issue: dict[str, Any],
    context: dict[str, Any],
    variables: list[SystemVariableSchema],
    relationships: list[CausalRelationshipSchema],
    loops: list[FeedbackLoopSchema],
    uncertainty_findings: list[UncertaintyFindingSchema],
    assumptions: list[SystemAssumptionSchema],
    algorithm_version: str,
    configuration_snapshot: dict[str, Any],
    execution_ms: float,
) -> SystemThinkingReportSchema:
    """Assemble full structured System Thinking report separating findings, hypotheses, and validated items."""
    reinforcing = [lp for lp in loops if lp.loop_type == "reinforcing"]
    balancing = [lp for lp in loops if lp.loop_type == "balancing"]
    unclassified = [lp for lp in loops if lp.loop_type == "unclassified"]

    epistemic_sep = {
        "source_reported_findings": [
            r.relationship_id for r in relationships if r.relationship_type == "reported_causal_claim"
        ],
        "analytical_hypotheses": [
            r.relationship_id for r in relationships if r.relationship_type in {"causal_hypothesis", "association_only"}
        ],
        "expert_validated_elements": [
            r.relationship_id for r in relationships if r.validation_status == "expert_validated"
        ],
        "unknown_information": [
            r.relationship_id for r in relationships if r.polarity == "unknown" or r.delay.delay_status == "unknown"
        ],
    }

    limitations = [
        "Qualitative conceptual Causal Loop Diagram only; does not perform quantitative System Dynamics simulation.",
        "Detected feedback loops depend on bounded graph depth and require expert validation before policy use.",
    ]

    return SystemThinkingReportSchema(
        analysis_id=analysis_id,
        version_number=version_number,
        target_issue=target_issue,
        context=context,
        variables=variables,
        relationships=relationships,
        reinforcing_loops=reinforcing,
        balancing_loops=balancing,
        unclassified_loops=unclassified,
        delay_assessments=[r.delay for r in relationships],
        uncertainty_findings=uncertainty_findings,
        assumptions=assumptions,
        epistemic_separation=epistemic_sep,
        limitations=limitations,
        algorithm_version=algorithm_version,
        configuration_snapshot=configuration_snapshot,
        execution_ms=round(execution_ms, 2),
        created_at=datetime.now(timezone.utc),
    )

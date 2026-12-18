"""Conceptual system variable extraction distinguishing variables from actors/locations."""

import re
import uuid

from app.schemas.nlp.graph import GraphNodeSchema
from app.schemas.nlp.system_thinking import SystemVariableSchema, VariableType

_STOCK_RE = re.compile(
    r"\b(?:cadangan|stock|kualitas|quality|kapasitas|capacity|jumlah|jumlah\s+tenaga|pendapatan|income|"
    r"infrastruktur|infrastructure|ketahanan|security|kesehatan|kelembagaan|modal|lahan|tanah|soil)\b",
    re.IGNORECASE,
)
_FLOW_RE = re.compile(
    r"\b(?:laju|rate|tingkat|level|produksi|production|konsumsi|consumption|investasi|investment|"
    r"distribusi|distribution|peningkatan|penurunan|pertumbuhan|growth|emisi|aliran|arus)\b",
    re.IGNORECASE,
)
_PURE_ACTOR_OR_LOC_RE = re.compile(
    r"^(?:pemerintah|pemkab|pemda|dinas|kementerian|kelompok\s+tani|petani|masyarakat|warga|"
    r"kabupaten|kecamatan|desa|provinsi|kota)\b",
    re.IGNORECASE,
)
_TEXT_VAR_RE = re.compile(
    r"\b(?:produktivitas\s+pertanian|pendapatan\s+petani|penghasilan\s+petani|kemampuan\s+investasi(?:\s+pertanian)?|"
    r"akses\s+pasar|biaya\s+produksi|ketersediaan\s+air|cadangan\s+air|kualitas\s+tanah|akses\s+teknologi|"
    r"ketersediaan\s+pangan|penggunaan\s+air|tekanan\s+terhadap\s+cadangan\s+air|upaya\s+pembatasan\s+penggunaan\s+air|"
    r"kapasitas\s+kelembagaan(?:\s+\w+)?|agricultural\s+productivity|farmer\s+income|investment\s+capacity|"
    r"water\s+availability|water\s+use|production\s+cost|food\s+security)\b",
    re.IGNORECASE,
)


def classify_variable_type(name: str, node_type: str | None = None) -> VariableType:
    """Classify a variable conceptually as stock_like, flow_like, parameter, or unknown."""
    if node_type == "Indicator":
        return "parameter"
    if _FLOW_RE.search(name):
        return "flow_like"
    if _STOCK_RE.search(name):
        return "stock_like"
    return "auxiliary" if node_type in {"Cause", "Impact", "Issue"} else "unknown"


def _is_pure_actor_or_location(name: str, node_type: str) -> bool:
    """Distinguish pure actors/organizations/locations from measurable system variables."""
    if node_type == "Location":
        return True
    if node_type in {"Entity", "Organization", "Government"}:
        # Allow if it explicitly expresses a measurable condition such as 'Kapasitas kelembagaan ...'
        if _STOCK_RE.search(name) or _FLOW_RE.search(name):
            return False
        return True
    if _PURE_ACTOR_OR_LOC_RE.match(name.strip()) and not (_STOCK_RE.search(name) or _FLOW_RE.search(name)):
        return True
    return False


def extract_variables_from_graph_nodes(
    *,
    analysis_id: str,
    nodes: list[GraphNodeSchema],
    geographic_scope: str | None = None,
    temporal_scope: str | None = None,
) -> list[SystemVariableSchema]:
    """Extract conceptual system variables from Knowledge Graph nodes, filtering pure actors/locations."""
    variables: list[SystemVariableSchema] = []
    for node in nodes:
        if _is_pure_actor_or_location(node.canonical_name, node.node_type):
            continue
        vtype = classify_variable_type(node.canonical_name, node.node_type)
        variables.append(
            SystemVariableSchema(
                variable_id=f"VAR-{uuid.uuid4().hex[:10].upper()}",
                analysis_id=analysis_id,
                version_number=1,
                canonical_name=node.canonical_name.strip().lower(),
                display_name=node.canonical_name.strip(),
                description=node.description or f"Conceptual variable derived from {node.node_type} '{node.canonical_name}'.",
                variable_type=vtype,
                domain=node.domain,
                unit=None,  # Never fabricate units
                geographic_scope=geographic_scope,
                temporal_scope=temporal_scope,
                source_claim_ids=[],
                source_evidence_ids=[],
                source_node_ids=[node.id],
                extraction_method="graph_node_mapping",
                source_type=node.source_type,
                validation_status="draft",
                review_status="pending_review",
            )
        )
    return variables


def extract_variables_from_texts(
    *,
    analysis_id: str,
    texts: list[str],
    domain: str | None = None,
    geographic_scope: str | None = None,
    temporal_scope: str | None = None,
    claim_ids_by_idx: dict[int, str] | None = None,
) -> list[SystemVariableSchema]:
    """Extract candidate system variables from Indonesian/English policy texts or claims."""
    variables: list[SystemVariableSchema] = []
    seen_surface: set[str] = set()
    for idx, text in enumerate(texts):
        for match in _TEXT_VAR_RE.finditer(text):
            phrase = match.group(0).strip()
            key = phrase.lower()
            if key in seen_surface:
                continue
            seen_surface.add(key)
            claim_id = claim_ids_by_idx.get(idx) if claim_ids_by_idx else None
            variables.append(
                SystemVariableSchema(
                    variable_id=f"VAR-{uuid.uuid4().hex[:10].upper()}",
                    analysis_id=analysis_id,
                    version_number=1,
                    canonical_name=key,
                    display_name=phrase[0].upper() + phrase[1:],
                    description=f"Extracted from text span [{match.start()}:{match.end()}].",
                    variable_type=classify_variable_type(phrase),
                    domain=domain,
                    unit=None,
                    geographic_scope=geographic_scope,
                    temporal_scope=temporal_scope,
                    source_claim_ids=[claim_id] if claim_id else [],
                    source_evidence_ids=[],
                    source_node_ids=[],
                    extraction_method="rule_based_text",
                    source_type="extracted",
                    validation_status="draft",
                    review_status="pending_review",
                )
            )
    return variables

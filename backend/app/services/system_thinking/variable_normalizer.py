"""Variable normalization with alias dictionary and unsafe-merge guard."""

from dataclasses import dataclass, field
import re
import unicodedata
import uuid

from app.schemas.nlp.system_thinking import SystemVariableSchema, VariableAliasSchema
from app.services.entity_resolution.similarity_matcher import compute_string_similarity

CURATED_VARIABLE_ALIASES: dict[str, str] = {
    "pendapatan petani": "farmer_income",
    "penghasilan petani": "farmer_income",
    "farmer income": "farmer_income",
    "produktivitas pertanian": "agricultural_productivity",
    "agricultural productivity": "agricultural_productivity",
    "kemampuan investasi pertanian": "agricultural_investment_capacity",
    "kemampuan investasi": "agricultural_investment_capacity",
    "investment capacity": "agricultural_investment_capacity",
    "ketersediaan air": "water_availability",
    "water availability": "water_availability",
    "penggunaan air": "water_use",
    "water use": "water_use",
    "tekanan terhadap cadangan air": "water_reserve_pressure",
    "upaya pembatasan penggunaan air": "water_restriction_effort",
    "biaya produksi": "production_cost",
    "production cost": "production_cost",
    "ketahanan pangan": "food_security",
    "food security": "food_security",
}


def _to_canonical_slug(text: str) -> str:
    norm = unicodedata.normalize("NFKC", text).strip().lower()
    norm = re.sub(r"\s+", " ", norm)
    if norm in CURATED_VARIABLE_ALIASES:
        return CURATED_VARIABLE_ALIASES[norm]
    slug = re.sub(r"[^a-z0-9]+", "_", norm).strip("_")
    return slug or "unnamed_variable"


@dataclass
class AmbiguousVariablePair:
    variable_a_id: str
    variable_b_id: str
    name_a: str
    name_b: str
    similarity: float
    reason: str


@dataclass
class NormalizationResult:
    variables: list[SystemVariableSchema]
    ambiguous_pairs: list[AmbiguousVariablePair] = field(default_factory=list)


def normalize_variables(raw_variables: list[SystemVariableSchema]) -> NormalizationResult:
    """Normalize and merge exact/alias-matched variables while flagging ambiguous similar pairs."""
    merged_by_key: dict[str, SystemVariableSchema] = {}
    ambiguous: list[AmbiguousVariablePair] = []

    for var in raw_variables:
        clean_display = unicodedata.normalize("NFKC", re.sub(r"\s+", " ", var.display_name)).strip()
        slug = _to_canonical_slug(clean_display)
        is_alias_match = clean_display.lower() in CURATED_VARIABLE_ALIASES

        if slug in merged_by_key:
            existing = merged_by_key[slug]
            # Merge provenance safely for exact canonical or curated alias matches
            existing.source_claim_ids = list(dict.fromkeys(existing.source_claim_ids + var.source_claim_ids))
            existing.source_evidence_ids = list(dict.fromkeys(existing.source_evidence_ids + var.source_evidence_ids))
            existing.source_node_ids = list(dict.fromkeys(existing.source_node_ids + var.source_node_ids))
            if clean_display.lower() != existing.display_name.lower():
                existing.aliases.append(
                    VariableAliasSchema(
                        alias_id=f"VAL-{uuid.uuid4().hex[:10].upper()}",
                        variable_id=existing.variable_id,
                        alias_text=clean_display,
                        matching_method="alias_dictionary" if is_alias_match else "exact_canonical",
                        similarity_score=1.0,
                    )
                )
            continue

        # Check for high-similarity non-exact pairs — NEVER auto-merge!
        for existing in merged_by_key.values():
            sim = compute_string_similarity(clean_display.lower(), existing.display_name.lower())
            if 0.72 <= sim < 0.99:
                ambiguous.append(
                    AmbiguousVariablePair(
                        variable_a_id=existing.variable_id,
                        variable_b_id=var.variable_id,
                        name_a=existing.display_name,
                        name_b=clean_display,
                        similarity=round(sim, 4),
                        reason="High surface similarity without exact or curated alias match; requires human review.",
                    )
                )

        merged_by_key[slug] = var.model_copy(
            update={
                "canonical_name": slug,
                "display_name": clean_display,
            }
        )

    return NormalizationResult(
        variables=list(merged_by_key.values()),
        ambiguous_pairs=ambiguous,
    )

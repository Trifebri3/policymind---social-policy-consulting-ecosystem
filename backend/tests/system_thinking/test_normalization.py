"""Tests for variable normalization, alias merging, and unsafe-merge prevention (Sprint 5B)."""

from app.schemas.nlp.system_thinking import SystemVariableSchema
from app.services.system_thinking.variable_normalizer import normalize_variables


def _var(vid: str, name: str, claim_id: str) -> SystemVariableSchema:
    return SystemVariableSchema(
        variable_id=vid,
        analysis_id="ST-1",
        canonical_name=name.lower(),
        display_name=name,
        source_claim_ids=[claim_id],
    )


def test_curated_alias_merges_and_records_alias_audit():
    v1 = _var("V1", "Pendapatan petani", "C1")
    v2 = _var("V2", "Penghasilan petani", "C2")
    v3 = _var("V3", "Farmer income", "C3")

    res = normalize_variables([v1, v2, v3])
    assert len(res.variables) == 1
    merged = res.variables[0]
    assert merged.canonical_name == "farmer_income"
    assert set(merged.source_claim_ids) == {"C1", "C2", "C3"}
    assert len(merged.aliases) == 2


def test_similar_non_alias_variables_are_not_auto_merged():
    v1 = _var("V1", "Kualitas air irigasi desa", "C1")
    v2 = _var("V2", "Kualitas air minum desa", "C2")

    res = normalize_variables([v1, v2])
    assert len(res.variables) == 2
    assert len(res.ambiguous_pairs) == 1
    assert "human review" in res.ambiguous_pairs[0].reason.lower()

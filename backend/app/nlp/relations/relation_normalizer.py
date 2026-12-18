"""Relation predicate normalization keeping raw extracted fields intact."""

_PREDICATE_CANONICAL_MAP: dict[str, str] = {
    "MAY_INCREASE": "MAY_CONTRIBUTE_TO",
    "MAY_REDUCE": "MITIGATES",
    "MAY_WORSEN": "EXACERBATES",
}


def normalize_predicate(predicate: str) -> str:
    """Map specialized directional predicates to broader canonical categories for aggregation."""
    clean = predicate.strip().upper()
    return _PREDICATE_CANONICAL_MAP.get(clean, clean)

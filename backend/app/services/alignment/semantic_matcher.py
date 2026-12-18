"""Bilingual exact, lexical, and semantic candidate matcher (candidates only, not alignment proof)."""

from dataclasses import dataclass
import re

BILINGUAL_CONCEPT_MAP: dict[str, set[str]] = {
    "pangan": {"food", "hunger", "agricultural", "agriculture", "nutrition", "food security"},
    "pertanian": {"agricultural", "agriculture", "farming", "food producers", "crop"},
    "petani": {"farmers", "food producers", "small-scale", "agricultural"},
    "kemiskinan": {"poverty", "poor", "income", "livelihood"},
    "pendapatan": {"incomes", "income", "earnings", "livelihood"},
    "air": {"water", "freshwater", "irrigation", "water-use", "water scarcity"},
    "iklim": {"climate", "climate-related", "disaster", "resilience"},
    "infrastruktur": {"infrastructure", "logistics", "distribusi", "distribution"},
    "logistik": {"logistics", "distribution", "distribusi", "supply"},
    "produktivitas": {"productivity", "production", "yield"},
}


@dataclass(frozen=True)
class CandidateMatchResult:
    matched: bool
    methods: list[str]
    lexical_score: float
    matched_terms: list[str]


def _tokenize_with_expansion(texts: list[str]) -> set[str]:
    tokens: set[str] = set()
    for t in texts:
        for tok in re.findall(r"[a-z0-9_.-]+", t.lower()):
            if len(tok) < 3:
                continue
            tokens.add(tok)
            if tok in BILINGUAL_CONCEPT_MAP:
                tokens.update(BILINGUAL_CONCEPT_MAP[tok])
    return tokens


def match_candidate_text(
    *,
    query_terms: list[str],
    candidate_code: str,
    candidate_text: str,
) -> CandidateMatchResult:
    """Match problem/factor terms against an SDG target or policy provision."""
    methods: list[str] = []
    matched_terms: list[str] = []

    cand_low = candidate_text.lower()
    code_low = candidate_code.lower()

    for q in query_terms:
        ql = q.strip().lower()
        if not ql:
            continue
        if ql == code_low or (len(ql) >= 4 and ql in cand_low):
            methods.append("exact_match")
            matched_terms.append(q)

    q_tokens = _tokenize_with_expansion(query_terms)
    c_tokens = set(re.findall(r"[a-z0-9_.-]+", cand_low))
    overlap = sorted(q_tokens & c_tokens)

    if overlap:
        methods.append("lexical_bilingual_match")
        matched_terms.extend(overlap)

    score = len(overlap) / max(1, min(len(q_tokens), 8))
    score = min(1.0, round(score, 4))

    return CandidateMatchResult(
        matched=bool(methods),
        methods=list(dict.fromkeys(methods)),
        lexical_score=score,
        matched_terms=list(dict.fromkeys(matched_terms))[:10],
    )

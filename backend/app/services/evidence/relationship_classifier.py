"""Evidence relationship classifier: supports, contradicts, contextualizes, or mentions."""

import re

from app.nlp.relations.negation_detector import detect_negation
from app.schemas.nlp.evidence_link import EvidenceRelationshipType

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_CONTRADICTION_RE = re.compile(
    r"\b(?:bertentangan|membantah|menyangkal|sebaliknya|tidak\s+terbukti|bukan\s+penyebab|"
    r"contradicts?|contrary\s+to|refutes?|disputes?|no\s+evidence|however)\b",
    re.IGNORECASE,
)
_CONTEXT_RE = re.compile(
    r"\b(?:konteks|latar\s+belakang|wilayah|berlokasi\s+di|pada\s+tahun|secara\s+umum|"
    r"context|background|region|located\s+in|historically)\b",
    re.IGNORECASE,
)


def _token_overlap(a: str, b: str) -> float:
    ta = set(_TOKEN_RE.findall(a.lower()))
    tb = set(_TOKEN_RE.findall(b.lower()))
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def classify_evidence_relationship(
    claim_text: str,
    claim_polarity: str,
    quote_text: str,
) -> tuple[EvidenceRelationshipType, str]:
    """Classify how a quotation relates to a claim without assuming co-occurrence == support."""
    overlap = _token_overlap(claim_text, quote_text)
    ev_neg = detect_negation(quote_text)

    # 1. Explicit contradiction markers or opposite polarity with shared topic
    if _CONTRADICTION_RE.search(quote_text) or (
        overlap >= 0.25 and ev_neg.negation and claim_polarity == "positive"
    ):
        return (
            "contradicts",
            "Quotation contains contradiction cues or opposing polarity relative to the claim.",
        )

    # 2. Direct textual support (high lexical overlap and aligned polarity)
    if overlap >= 0.45 and (
        (claim_polarity == "positive" and not ev_neg.negation)
        or (claim_polarity == "negative" and ev_neg.negation)
    ):
        return (
            "supports",
            "Quotation directly states the claim proposition with aligned polarity.",
        )

    # 3. Contextualization (geographic/temporal/background framing)
    if _CONTEXT_RE.search(quote_text) or overlap >= 0.20:
        return (
            "contextualizes",
            "Quotation provides background, temporal, or geographic context without directly proving the claim.",
        )

    # 4. Mentions
    return (
        "mentions",
        "Quotation references related terms without establishing support, contradiction, or context.",
    )

"""Versioned deterministic claim type classifier (Indonesian and English)."""

import re

from app.schemas.nlp.claim import ClaimType

CLAIM_CLASSIFIER_VERSION = "2026.01"

_STATISTICAL_RE = re.compile(
    r"(?:\b\d+(?:[.,]\d+)?\s*(?:%|persen|percent|hektare?|ha|miliar|triliun|juta|ribu|orang|kk|hectares?|million|billion|thousand)\b|"
    r"\b(?:sekitar|sebanyak|mencapai|approximately|about)\s+\d+(?:[.,]\d+)?\b)",
    re.IGNORECASE,
)
_CAUSAL_RE = re.compile(
    r"\b(?:menyebabkan|mengakibatkan|memicu|berkontribusi\s+terhadap|berdampak\s+(?:pada|terhadap)|"
    r"meningkatkan\s+risiko|menurunkan|memperburuk|berkaitan\s+dengan|"
    r"causes?|leads?\s+to|contributes?\s+to|increases?|reduces?|worsens?|exacerbates?|associated\s+with)\b",
    re.IGNORECASE,
)
_NORMATIVE_RE = re.compile(
    r"\b(?:harus|perlu|wajib|sebaiknya|seyogyanya|must|should|ought\s+to|needs?\s+to)\b",
    re.IGNORECASE,
)
_PREDICTIVE_RE = re.compile(
    r"\b(?:akan|diproyeksikan|diperkirakan|berpotensi|will|projected\s+to|expected\s+to|forecast)\b",
    re.IGNORECASE,
)
_ATTRIBUTION_RE = re.compile(
    r"\b(?:menurut|menyatakan\s+bahwa|melaporkan\s+bahwa|berdasarkan\s+laporan|"
    r"according\s+to|states?\s+that|reported\s+that|findings?\s+show)\b",
    re.IGNORECASE,
)
_DECLARATIVE_HINT_RE = re.compile(
    r"\b(?:adalah|merupakan|mengalami|memiliki|terdapat|menunjukkan|is|are|was|were|has|have|shows?|remains?)\b",
    re.IGNORECASE,
)


def classify_claim_type(claim_text: str) -> ClaimType:
    """Classify a claim into descriptive, statistical, causal, normative, predictive, attribution, or unknown."""
    if not claim_text or not claim_text.strip():
        return "unknown"

    if _STATISTICAL_RE.search(claim_text):
        return "statistical"
    if _CAUSAL_RE.search(claim_text):
        return "causal"
    if _NORMATIVE_RE.search(claim_text):
        return "normative"
    if _ATTRIBUTION_RE.search(claim_text):
        return "attribution"
    if _PREDICTIVE_RE.search(claim_text):
        return "predictive"
    if _DECLARATIVE_HINT_RE.search(claim_text):
        return "descriptive"
    return "unknown"

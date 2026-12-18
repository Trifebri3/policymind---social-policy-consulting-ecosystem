"""Query normalization, language detection, keyword extraction, and intent classification."""

import re

from app.nlp.preprocessing.language_detector import detect_language
from app.nlp.preprocessing.normalizer import normalize_text
from app.schemas.nlp.retrieval import ProcessedQuery, QueryIntent

_STOPWORDS = {
    "yang", "dan", "di", "ke", "dari", "untuk", "dengan", "pada", "adalah", "ini", "itu",
    "apa", "mengapa", "kenapa", "bagaimana", "banyak", "saat", "the", "and", "of", "to",
    "in", "for", "with", "on", "is", "are", "why", "how", "what", "when", "do", "does",
}
_TOKEN_RE = re.compile(r"[a-z0-9]+(?:[._-][a-z0-9]+)*")

_CAUSAL_RE = re.compile(r"\b(?:mengapa|kenapa|penyebab|akibat|dampak|why|cause|causes|impact|effect)\b", re.IGNORECASE)
_STAT_RE = re.compile(r"\b(?:berapa|persentase|tingkat|angka|statistik|how\s+many|rate|percentage|statistics)\b", re.IGNORECASE)
_POLICY_RE = re.compile(r"\b(?:peraturan|undang-undang|uu|pp|kebijakan|sdg|target|policy|regulation|law)\b", re.IGNORECASE)
_INTERVENTION_RE = re.compile(r"\b(?:program|intervensi|solusi|strategi|mitigasi|intervention|mitigation|strategy)\b", re.IGNORECASE)
_COMPARE_RE = re.compile(r"\b(?:bandingkan|perbandingan|perbedaan|compare|comparison|versus|vs)\b", re.IGNORECASE)
_FACTUAL_RE = re.compile(r"\b(?:siapa|kapan|dimana|di\s+mana|definisi|who|where|when|what\s+is)\b", re.IGNORECASE)


def _classify_intent(query: str) -> QueryIntent:
    if _CAUSAL_RE.search(query):
        return "causal_research"
    if _STAT_RE.search(query):
        return "statistical_lookup"
    if _POLICY_RE.search(query):
        return "policy_lookup"
    if _INTERVENTION_RE.search(query):
        return "intervention_research"
    if _COMPARE_RE.search(query):
        return "comparison"
    if _FACTUAL_RE.search(query):
        return "factual_lookup"
    return "general_exploration"


def process_query(query: str, language_hint: str | None = None) -> ProcessedQuery:
    """Process user query while preserving original_query and intent metadata."""
    normalized = normalize_text(query)
    lang = (language_hint or detect_language(normalized).language).strip().lower()
    tokens = _TOKEN_RE.findall(normalized.lower())
    keywords = list(dict.fromkeys(t for t in tokens if t not in _STOPWORDS and len(t) > 1))
    intent = _classify_intent(normalized)

    return ProcessedQuery(
        original_query=query,
        normalized_query=normalized,
        language=lang,
        intent=intent,
        keywords=keywords,
        expanded_queries=[],
    )

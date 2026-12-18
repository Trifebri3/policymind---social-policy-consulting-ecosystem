"""Language detection supporting Indonesian, English, and safe unknown fallback."""

import re

from langdetect import DetectorFactory, LangDetectException, detect_langs

from app.schemas.nlp.document import LanguageDetectionResult

# Ensure deterministic predictions across runs
DetectorFactory.seed = 0

_ALPHA_WORD_RE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ]+")

_ID_MARKERS = {
    "yang",
    "dan",
    "di",
    "ke",
    "dari",
    "untuk",
    "dengan",
    "pada",
    "adalah",
    "ini",
    "itu",
    "pemerintah",
    "kebijakan",
    "masyarakat",
    "pembangunan",
    "daerah",
    "negara",
    "tidak",
    "dapat",
    "akan",
}

_EN_MARKERS = {
    "the",
    "and",
    "of",
    "to",
    "in",
    "for",
    "with",
    "on",
    "is",
    "are",
    "this",
    "that",
    "government",
    "policy",
    "development",
    "community",
    "not",
    "can",
    "will",
    "from",
}


def detect_language(
    text: str,
    min_confidence: float = 0.60,
    min_chars: int = 15,
) -> LanguageDetectionResult:
    """Detect document/chunk language while preserving original text and handling short texts safely."""
    if not text or not text.strip():
        return LanguageDetectionResult(
            language="unknown",
            confidence=0.0,
            method="none",
            is_reliable=False,
        )

    cleaned = text.strip()
    words = [w.lower() for w in _ALPHA_WORD_RE.findall(cleaned)]
    if not words:
        return LanguageDetectionResult(
            language="unknown",
            confidence=0.0,
            method="none",
            is_reliable=False,
        )

    # Short or low-word-count texts: check lexical markers conservatively before statistical detection
    if len(cleaned) < min_chars or len(words) < 4:
        id_hits = sum(1 for w in words if w in _ID_MARKERS)
        en_hits = sum(1 for w in words if w in _EN_MARKERS)
        if id_hits > en_hits and id_hits >= 1:
            return LanguageDetectionResult(
                language="id",
                confidence=0.55,
                method="short_text_heuristic",
                is_reliable=False,
            )
        if en_hits > id_hits and en_hits >= 1:
            return LanguageDetectionResult(
                language="en",
                confidence=0.55,
                method="short_text_heuristic",
                is_reliable=False,
            )
        return LanguageDetectionResult(
            language="unknown",
            confidence=0.0,
            method="short_text_heuristic",
            is_reliable=False,
        )

    try:
        candidates = detect_langs(cleaned[:5000])
        if not candidates:
            return LanguageDetectionResult(
                language="unknown",
                confidence=0.0,
                method="langdetect",
                is_reliable=False,
            )

        top = candidates[0]
        prob = round(float(top.prob), 4)
        if prob < min_confidence:
            return LanguageDetectionResult(
                language="unknown",
                confidence=prob,
                method="langdetect",
                is_reliable=False,
            )

        return LanguageDetectionResult(
            language=str(top.lang),
            confidence=prob,
            method="langdetect",
            is_reliable=True,
        )
    except LangDetectException:
        return LanguageDetectionResult(
            language="unknown",
            confidence=0.0,
            method="langdetect",
            is_reliable=False,
        )

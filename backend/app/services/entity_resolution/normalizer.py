"""Entity surface normalization for Knowledge Graph resolution."""

import re
import unicodedata

from app.nlp.ner.entity_dictionary import ENTITY_ALIAS_MAP

_PUNCT_RE = re.compile(r"[^\w\s-]")
_SPACE_RE = re.compile(r"\s+")


def normalize_for_resolution(surface: str, entity_type: str | None = None) -> tuple[str, str]:
    """Return (comparison_key, canonical_name) without mutating original_surface_form."""
    nfc = unicodedata.normalize("NFC", surface)
    cleaned = _SPACE_RE.sub(" ", nfc).strip()
    no_punct = _PUNCT_RE.sub(" ", cleaned)
    no_punct = _SPACE_RE.sub(" ", no_punct).strip()

    # Expand common Indonesian administrative abbreviations for comparison
    expanded = re.sub(r"\bPemkab\b", "Pemerintah Kabupaten", no_punct, flags=re.IGNORECASE)
    expanded = re.sub(r"\bPemkot\b", "Pemerintah Kota", expanded, flags=re.IGNORECASE)
    expanded = re.sub(r"\bPemda\b", "Pemerintah Daerah", expanded, flags=re.IGNORECASE)
    expanded = re.sub(r"\bKab\b", "Kabupaten", expanded, flags=re.IGNORECASE)
    expanded = _SPACE_RE.sub(" ", expanded).strip()

    alias_key = cleaned.lower()
    if alias_key in ENTITY_ALIAS_MAP:
        canonical, expected_type = ENTITY_ALIAS_MAP[alias_key]
        if entity_type is None or entity_type == expected_type:
            return canonical.lower(), canonical

    exp_key = expanded.lower()
    if exp_key in ENTITY_ALIAS_MAP:
        canonical, expected_type = ENTITY_ALIAS_MAP[exp_key]
        if entity_type is None or entity_type == expected_type:
            return canonical.lower(), canonical

    return exp_key, expanded

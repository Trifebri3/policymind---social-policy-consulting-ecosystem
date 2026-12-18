"""Entity surface normalization preserving original text separately."""

import re
import unicodedata

from app.nlp.ner.entity_dictionary import CURATED_DICTIONARY, ENTITY_ALIAS_MAP

_SPACE_RE = re.compile(r"\s+")
_SDG_NUM_RE = re.compile(r"\b(?:SDG|TPB|Sustainable Development Goals?)\s*(?:No\.?\s*)?(\d{1,2})\b", re.IGNORECASE)
_YEAR_RANGE_RE = re.compile(r"^(\d{4})\s*[–\-]\s*(\d{4})$")

_DICT_CANONICAL: dict[str, str] = {
    entry.term.lower(): entry.canonical_name for entry in CURATED_DICTIONARY
}


def normalize_entity_surface(surface: str, entity_type: str | None = None) -> str:
    """Normalize an entity surface form to a canonical name without altering original_text."""
    cleaned = unicodedata.normalize("NFC", surface)
    cleaned = _SPACE_RE.sub(" ", cleaned).strip()
    if not cleaned:
        return ""

    key = cleaned.lower()

    # 1. Explicit alias dictionary lookup (type-checked when entity_type is provided)
    if key in ENTITY_ALIAS_MAP:
        canonical, expected_type = ENTITY_ALIAS_MAP[key]
        if entity_type is None or entity_type == expected_type:
            return canonical

    # 2. Curated dictionary canonical name lookup
    if key in _DICT_CANONICAL:
        return _DICT_CANONICAL[key]

    # 3. Structured SDG normalization (e.g., 'tpb 2' -> 'SDG 2')
    if entity_type == "SDG" or _SDG_NUM_RE.fullmatch(cleaned):
        m = _SDG_NUM_RE.search(cleaned)
        if m:
            return f"SDG {int(m.group(1))}"

    # 4. Year range normalization
    ym = _YEAR_RANGE_RE.fullmatch(cleaned)
    if ym:
        return f"{ym.group(1)}-{ym.group(2)}"

    return cleaned

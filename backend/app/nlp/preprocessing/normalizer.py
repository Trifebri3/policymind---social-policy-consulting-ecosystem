"""Unicode, whitespace, artifact, and repeated header/footer normalization."""

from collections import Counter
import re
import unicodedata

from app.schemas.nlp.document import ExtractedSegment, NormalizedTextResult

_ZERO_WIDTH_RE = re.compile(r"[\u200b\u200c\u200d\ufeff\u00ad]")
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_HYPHEN_LINEBREAK_RE = re.compile(r"([A-Za-zÀ-ÖØ-öø-ÿ])-\s*\n\s*([A-Za-zÀ-ÖØ-öø-ÿ])")
_MULTI_SPACE_RE = re.compile(r"[ \t]+")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")


def normalize_text(text: str) -> str:
    """Normalize Unicode, control artifacts, and whitespace while preserving semantic content."""
    if not text:
        return ""

    # 1. Unicode NFC normalization
    normalized = unicodedata.normalize("NFC", text)

    # 2. Replace non-breaking spaces and normalize line endings
    normalized = normalized.replace("\u00a0", " ").replace("\r\n", "\n").replace("\r", "\n")

    # 3. Remove zero-width & soft-hyphen extraction artifacts and control chars
    normalized = _ZERO_WIDTH_RE.sub("", normalized)
    normalized = _CONTROL_CHARS_RE.sub("", normalized)

    # 4. Rejoin words broken across PDF line-wraps with a trailing hyphen
    normalized = _HYPHEN_LINEBREAK_RE.sub(r"\1\2", normalized)

    # 5. Clean horizontal whitespace per line while preserving paragraph boundaries
    lines = [_MULTI_SPACE_RE.sub(" ", line).strip() for line in normalized.split("\n")]
    normalized = "\n".join(lines)

    # 6. Collapse excessive blank lines
    normalized = _MULTI_NEWLINE_RE.sub("\n\n", normalized).strip()
    return normalized


def _detect_repeated_edge_lines(page_texts: list[str]) -> set[str]:
    """Detect repeated headers/footers appearing on >=60% of pages (minimum 3 pages)."""
    if len(page_texts) < 3:
        return set()

    first_lines: Counter[str] = Counter()
    last_lines: Counter[str] = Counter()

    for page_text in page_texts:
        lines = [line.strip() for line in page_text.splitlines() if line.strip()]
        if not lines:
            continue
        if len(lines[0]) <= 120:
            first_lines[lines[0]] += 1
        if len(lines) > 1 and len(lines[-1]) <= 120:
            last_lines[lines[-1]] += 1

    threshold = max(3, int(len(page_texts) * 0.6))
    repeated: set[str] = set()
    for line, count in first_lines.items():
        if count >= threshold:
            repeated.add(line)
    for line, count in last_lines.items():
        if count >= threshold:
            repeated.add(line)
    return repeated


def normalize_segments(segments: list[ExtractedSegment]) -> tuple[NormalizedTextResult, list[str]]:
    """Normalize all extracted segments, removing reliably detected repeated page headers/footers.

    Returns (NormalizedTextResult, per_segment_normalized_texts) while keeping original_text intact.
    """
    original_parts = [seg.text for seg in segments if seg.text]
    original_text = "\n\n".join(original_parts)

    # Identify repeated headers/footers across multi-page documents (e.g., PDFs)
    page_normalized = [
        normalize_text(seg.text)
        for seg in segments
        if seg.page is not None and seg.text and seg.extraction_status == "extracted"
    ]
    repeated_edges = _detect_repeated_edge_lines(page_normalized)

    per_segment_normalized: list[str] = []
    notes: list[str] = ["Applied Unicode NFC normalization and whitespace cleanup."]
    if repeated_edges:
        notes.append(f"Removed {len(repeated_edges)} repeated page header/footer pattern(s).")

    for seg in segments:
        if not seg.text:
            per_segment_normalized.append("")
            continue

        norm = normalize_text(seg.text)
        if repeated_edges and seg.page is not None:
            filtered_lines = [
                line for line in norm.splitlines() if line.strip() not in repeated_edges
            ]
            norm = "\n".join(filtered_lines).strip()

        per_segment_normalized.append(norm)

    combined_normalized = "\n\n".join(t for t in per_segment_normalized if t)
    result = NormalizedTextResult(
        original_text=original_text,
        normalized_text=combined_normalized,
        removed_headers_footers=sorted(repeated_edges),
        normalization_notes=notes,
    )
    return result, per_segment_normalized

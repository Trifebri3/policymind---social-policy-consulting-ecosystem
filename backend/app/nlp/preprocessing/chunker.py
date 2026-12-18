"""Structure-aware and sentence-aware semantic chunker with provenance preservation."""

from dataclasses import dataclass
import math
import re

from app.nlp.ingestion.document_loader import IngestedDocument
from app.schemas.nlp.document import (
    DocumentChunkSchema,
    ExtractedSegment,
    LanguageDetectionResult,
    SourceProvenance,
)

TOKENIZER_NAME = "whitespace_word_1.3x_approx"

# Common Indonesian/English abbreviations that should not trigger sentence splits
_ABBREVIATIONS = {
    "no.",
    "dr.",
    "prof.",
    "mr.",
    "mrs.",
    "ms.",
    "st.",
    "u.s.",
    "e.g.",
    "i.e.",
    "etc.",
    "dkk.",
    "dll.",
    "a.l.",
    "yth.",
    "s.d.",
    "hal.",
    "ps.",
    "ayat",
}

_SENTENCE_END_RE = re.compile(r"(?<=[.!?])\s+(?=[A-ZÀ-ÖØ-Ý0-9\"'(\[])")


def approximate_token_count(text: str) -> int:
    """Approximate subword token count using whitespace words * 1.3.

    Documented approximation for E5/XLM-R-style tokenizers when exact model tokenizers
    are not loaded in Sprint 3A.
    """
    words = text.split()
    if not words:
        return 0
    return max(1, math.ceil(len(words) * 1.3))


def split_sentences(text: str) -> list[str]:
    """Split text into sentences while respecting common abbreviations and list numbers."""
    if not text or not text.strip():
        return []

    paragraphs = [p.strip() for p in re.split(r"\n{2,}", text) if p.strip()]
    sentences: list[str] = []

    for para in paragraphs:
        # Collapse single line breaks inside a paragraph for clean sentence boundary detection
        flat = re.sub(r"\s*\n\s*", " ", para).strip()
        raw_parts = _SENTENCE_END_RE.split(flat)

        merged: list[str] = []
        for part in raw_parts:
            part = part.strip()
            if not part:
                continue
            if merged:
                prev_lower = merged[-1].lower()
                last_token = prev_lower.split()[-1] if prev_lower.split() else ""
                # Do not split after known abbreviations or single-digit list markers like "1."
                if last_token in _ABBREVIATIONS or re.fullmatch(r"\d{1,2}\.", last_token):
                    merged[-1] = f"{merged[-1]} {part}"
                    continue
            merged.append(part)

        sentences.extend(merged)

    return sentences


def _split_long_sentence(sentence: str, max_tokens: int) -> list[str]:
    """Split an exceptionally long sentence at word boundaries so it fits max_tokens."""
    words = sentence.split()
    if not words:
        return []
    max_words = max(1, int(max_tokens / 1.3))
    parts: list[str] = []
    for start in range(0, len(words), max_words):
        parts.append(" ".join(words[start : start + max_words]))
    return parts


@dataclass
class _Unit:
    text: str
    original_text: str
    tokens: int
    page: int | None
    section: str | None
    sheet: str | None
    row: int | None
    json_path: str | None
    extraction_method: str
    source_location: str
    start_offset: int
    end_offset: int


class SemanticChunker:
    """Structure-aware and sentence-aware chunker preserving full provenance."""

    def __init__(
        self,
        min_tokens: int = 400,
        target_tokens: int = 550,
        max_tokens: int = 700,
        overlap_ratio: float = 0.12,
    ) -> None:
        self.min_tokens = min_tokens
        self.target_tokens = target_tokens
        self.max_tokens = max_tokens
        self.overlap_ratio = overlap_ratio

    def chunk(
        self,
        doc: IngestedDocument,
        segments: list[ExtractedSegment],
        per_segment_normalized: list[str],
        full_normalized_text: str,
        language_result: LanguageDetectionResult,
    ) -> list[DocumentChunkSchema]:
        """Build provenance-preserving semantic chunks from normalized segments."""
        units: list[_Unit] = []
        search_cursor = 0

        for seg, norm_text in zip(segments, per_segment_normalized):
            if not norm_text or seg.extraction_status not in {"extracted", "partial"}:
                continue

            for sent in split_sentences(norm_text):
                sent_tokens = approximate_token_count(sent)
                sub_parts = (
                    _split_long_sentence(sent, self.max_tokens)
                    if sent_tokens > self.max_tokens
                    else [sent]
                )
                for part in sub_parts:
                    idx = full_normalized_text.find(part, search_cursor)
                    if idx == -1:
                        idx = full_normalized_text.find(part)
                    if idx != -1:
                        start_off = idx
                        end_off = idx + len(part)
                        search_cursor = end_off
                    else:
                        start_off = search_cursor
                        end_off = search_cursor + len(part)

                    units.append(
                        _Unit(
                            text=part,
                            original_text=seg.text,
                            tokens=approximate_token_count(part),
                            page=seg.page,
                            section=seg.section,
                            sheet=seg.sheet,
                            row=seg.row,
                            json_path=seg.json_path,
                            extraction_method=seg.extraction_method,
                            source_location=seg.source_location,
                            start_offset=start_off,
                            end_offset=end_off,
                        )
                    )

        if not units:
            return []

        overlap_budget = max(0, round(self.target_tokens * self.overlap_ratio))
        grouped: list[list[_Unit]] = []
        current_group: list[_Unit] = []
        current_tokens = 0

        for unit in units:
            if current_group and (current_tokens + unit.tokens > self.max_tokens):
                grouped.append(current_group)
                # Carry trailing sentences for overlap without exceeding overlap_budget
                overlap_units: list[_Unit] = []
                overlap_tokens = 0
                if overlap_budget > 0:
                    for prev_unit in reversed(current_group):
                        if overlap_tokens + prev_unit.tokens <= overlap_budget:
                            overlap_units.insert(0, prev_unit)
                            overlap_tokens += prev_unit.tokens
                        else:
                            break
                current_group = overlap_units
                current_tokens = overlap_tokens

            current_group.append(unit)
            current_tokens += unit.tokens

            if current_tokens >= self.target_tokens:
                grouped.append(current_group)
                overlap_units = []
                overlap_tokens = 0
                if overlap_budget > 0:
                    for prev_unit in reversed(current_group):
                        if overlap_tokens + prev_unit.tokens <= overlap_budget:
                            overlap_units.insert(0, prev_unit)
                            overlap_tokens += prev_unit.tokens
                        else:
                            break
                current_group = overlap_units
                current_tokens = overlap_tokens

        if current_group:
            # Avoid emitting a trailing chunk that is purely a duplicate of the previous overlap
            if not grouped or any(u not in grouped[-1] for u in current_group):
                grouped.append(current_group)

        chunks: list[DocumentChunkSchema] = []
        for idx, group in enumerate(grouped):
            chunk_text = " ".join(u.text for u in group).strip()
            # Deduplicate original segment texts in order
            seen_orig: list[str] = []
            for u in group:
                if u.original_text not in seen_orig:
                    seen_orig.append(u.original_text)
            orig_text = "\n\n".join(seen_orig)

            pages = sorted({u.page for u in group if u.page is not None})
            sections: list[str] = []
            for u in group:
                if u.section and u.section not in sections:
                    sections.append(u.section)

            first_u = group[0]
            last_u = group[-1]

            provenance = SourceProvenance(
                document_id=doc.document_id,
                original_filename=doc.original_filename,
                file_type=doc.file_type,
                mime_type=doc.mime_type,
                sha256=doc.sha256,
                source_type=doc.source_type,
                validation_status=doc.validation_status,
                extraction_method=first_u.extraction_method,
                source_location=first_u.source_location,
                page=first_u.page,
                section=first_u.section,
                sheet=first_u.sheet,
                row=first_u.row,
                json_path=first_u.json_path,
                ingested_at=doc.ingested_at,
            )

            chunks.append(
                DocumentChunkSchema(
                    chunk_id=f"{doc.document_id}-CH-{idx + 1:04d}",
                    document_id=doc.document_id,
                    chunk_index=idx,
                    text=chunk_text,
                    original_text=orig_text,
                    token_count_approx=approximate_token_count(chunk_text),
                    tokenizer=TOKENIZER_NAME,
                    page=pages[0] if pages else None,
                    pages=pages,
                    section=sections[0] if sections else None,
                    sections=sections,
                    start_offset=first_u.start_offset,
                    end_offset=last_u.end_offset,
                    language=language_result.language,
                    language_confidence=language_result.confidence,
                    source_type=doc.source_type,
                    validation_status=doc.validation_status,
                    source_provenance=provenance,
                )
            )

        return chunks

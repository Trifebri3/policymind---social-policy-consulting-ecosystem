"""Atomic claim segmenter preserving meaning and exact source offsets."""

from dataclasses import dataclass
import re

from app.services.claim_extraction.candidate_detector import CandidateSentence

_SPLIT_COORDINATOR_RE = re.compile(
    r"\s*(?:;\s+(?:furthermore,\s+|moreover,\s+|however,\s+)?|,\s+(?:sedangkan|serta|sementara\s+itu|while|whereas)\s+)\s*",
    re.IGNORECASE,
)

_CLAUSE_VERB_HINT_RE = re.compile(
    r"\b(?:adalah|merupakan|mengalami|menyebabkan|meningkatkan|menurunkan|memperburuk|"
    r"berkaitan|berkontribusi|menunjukkan|harus|perlu|akan|diduga|"
    r"is|are|was|were|causes?|leads?|contributes?|increases?|reduces?|worsens?|"
    r"affects?|mitigates?|must|should|will|shows?|reports?)\b|\d+",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class AtomicClaimSegment:
    """Atomic claim text with exact offsets within the parent chunk."""

    document_id: str
    chunk_id: str
    sentence_id: str
    claim_text: str
    start_offset: int
    end_offset: int


def segment_atomic_claims(
    candidate: CandidateSentence,
    split_compound: bool = True,
) -> list[AtomicClaimSegment]:
    """Split compound claims only when each resulting clause is self-contained and meaningful."""
    text = candidate.text
    if not split_compound:
        return [
            AtomicClaimSegment(
                document_id=candidate.document_id,
                chunk_id=candidate.chunk_id,
                sentence_id=candidate.sentence_id,
                claim_text=text,
                start_offset=candidate.start_offset,
                end_offset=candidate.start_offset + len(text),
            )
        ]

    parts: list[str] = []
    last_end = 0
    for m in _SPLIT_COORDINATOR_RE.finditer(text):
        left = text[last_end : m.start()].strip()
        right = text[m.end() :].strip()
        if (
            len(left.split()) >= 4
            and len(right.split()) >= 4
            and _CLAUSE_VERB_HINT_RE.search(left)
            and _CLAUSE_VERB_HINT_RE.search(right)
        ):
            parts.append(left)
            last_end = m.end()

    tail = text[last_end:].strip()
    if tail:
        parts.append(tail)

    if len(parts) <= 1:
        return [
            AtomicClaimSegment(
                document_id=candidate.document_id,
                chunk_id=candidate.chunk_id,
                sentence_id=candidate.sentence_id,
                claim_text=text,
                start_offset=candidate.start_offset,
                end_offset=candidate.start_offset + len(text),
            )
        ]

    segments: list[AtomicClaimSegment] = []
    cursor = 0
    for part in parts:
        rel_idx = text.find(part, cursor)
        if rel_idx == -1:
            rel_idx = cursor
        abs_start = candidate.start_offset + rel_idx
        abs_end = abs_start + len(part)
        cursor = rel_idx + len(part)
        segments.append(
            AtomicClaimSegment(
                document_id=candidate.document_id,
                chunk_id=candidate.chunk_id,
                sentence_id=candidate.sentence_id,
                claim_text=part,
                start_offset=abs_start,
                end_offset=abs_end,
            )
        )
    return segments

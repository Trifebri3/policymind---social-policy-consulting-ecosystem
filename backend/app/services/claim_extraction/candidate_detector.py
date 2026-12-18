"""Candidate informative claim sentence detector."""

from dataclasses import dataclass
import re

from app.nlp.relations.candidate_generator import segment_sentences_with_offsets

_HAS_NUMBER_RE = re.compile(r"\d")


@dataclass(frozen=True)
class CandidateSentence:
    """Informative sentence candidate with chunk and offset provenance."""

    document_id: str
    chunk_id: str
    sentence_id: str
    text: str
    start_offset: int
    end_offset: int


def detect_candidate_sentences(
    text: str,
    document_id: str,
    chunk_id: str,
    min_words: int = 4,
) -> list[CandidateSentence]:
    """Identify informative candidate sentences while excluding questions and empty fragments."""
    if not text or not text.strip():
        return []

    candidates: list[CandidateSentence] = []
    for span in segment_sentences_with_offsets(text, chunk_id=chunk_id):
        cleaned = span.text.strip()
        if not cleaned or cleaned.endswith("?"):
            continue
        words = cleaned.split()
        if len(words) < min_words and not _HAS_NUMBER_RE.search(cleaned):
            continue
        candidates.append(
            CandidateSentence(
                document_id=document_id,
                chunk_id=chunk_id,
                sentence_id=span.sentence_id,
                text=cleaned,
                start_offset=span.start_offset,
                end_offset=span.start_offset + len(cleaned) if text[span.start_offset : span.start_offset + len(cleaned)] == cleaned else span.end_offset,
            )
        )
    return candidates

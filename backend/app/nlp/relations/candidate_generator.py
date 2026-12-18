"""Sentence-aware, type-compatible entity pair candidate generator."""

from dataclasses import dataclass
import re

from app.nlp.relations.relation_registry import RelationRegistry
from app.schemas.nlp.entity import EntityRecordSchema


@dataclass(frozen=True)
class SentenceSpan:
    """Sentence slice with exact character offsets."""

    sentence_id: str
    text: str
    start_offset: int
    end_offset: int


@dataclass(frozen=True)
class RelationCandidatePair:
    """Ordered entity pair within a sentence window with compatible predicates."""

    subject: EntityRecordSchema
    object: EntityRecordSchema
    sentence_id: str
    sentence_text: str
    sentence_start: int
    sentence_end: int
    compatible_predicates: list[str]


def segment_sentences_with_offsets(text: str, chunk_id: str = "CH-001") -> list[SentenceSpan]:
    """Segment text into sentences while preserving exact character offsets."""
    if not text or not text.strip():
        return []

    spans: list[SentenceSpan] = []
    start = 0
    idx = 0
    for match in re.finditer(r"[.!?]+(?:\s+|$)|\n{2,}", text):
        end = match.end()
        if text[start:end].strip():
            idx += 1
            spans.append(
                SentenceSpan(
                    sentence_id=f"{chunk_id}-S-{idx:03d}",
                    text=text[start:end],
                    start_offset=start,
                    end_offset=end,
                )
            )
        start = end

    if start < len(text) and text[start:].strip():
        idx += 1
        spans.append(
            SentenceSpan(
                sentence_id=f"{chunk_id}-S-{idx:03d}",
                text=text[start:],
                start_offset=start,
                end_offset=len(text),
            )
        )
    return spans


def generate_candidate_pairs(
    text: str,
    entities: list[EntityRecordSchema],
    registry: RelationRegistry,
    chunk_id: str = "CH-001",
    context_window_sentences: int = 0,
    max_candidates: int = 50,
) -> list[RelationCandidatePair]:
    """Generate deduplicated, type-compatible entity pairs within the configured sentence window."""
    if not entities or len(entities) < 2:
        return []

    sentences = segment_sentences_with_offsets(text, chunk_id=chunk_id)
    if not sentences:
        return []

    # Map each entity to its containing sentence index
    sent_entities: dict[int, list[EntityRecordSchema]] = {i: [] for i in range(len(sentences))}
    for ent in entities:
        for s_idx, sent in enumerate(sentences):
            if ent.start_offset >= sent.start_offset and ent.end_offset <= sent.end_offset:
                sent_entities[s_idx].append(ent)
                break

    candidates: list[RelationCandidatePair] = []
    seen_pairs: set[tuple[str, str, str]] = set()

    for s_idx, sent in enumerate(sentences):
        window_ents: list[EntityRecordSchema] = []
        end_win = min(len(sentences), s_idx + 1 + context_window_sentences)
        for w_idx in range(s_idx, end_win):
            window_ents.extend(sent_entities[w_idx])

        window_ents.sort(key=lambda e: (e.start_offset, e.end_offset))

        for i in range(len(window_ents)):
            for j in range(i + 1, len(window_ents)):
                e1 = window_ents[i]
                e2 = window_ents[j]
                if e1.entity_id == e2.entity_id:
                    continue
                # Skip overlapping nested spans (e.g. Pemerintah Kabupaten Bandung vs Kabupaten Bandung)
                if max(e1.start_offset, e2.start_offset) < min(e1.end_offset, e2.end_offset):
                    continue

                # Forward order (e1 -> e2)
                compat_fwd = registry.compatible_predicates(e1.entity_type, e2.entity_type)
                if compat_fwd:
                    key = (e1.entity_id, e2.entity_id, sent.sentence_id)
                    if key not in seen_pairs:
                        seen_pairs.add(key)
                        candidates.append(
                            RelationCandidatePair(
                                subject=e1,
                                object=e2,
                                sentence_id=sent.sentence_id,
                                sentence_text=sent.text,
                                sentence_start=sent.start_offset,
                                sentence_end=sent.end_offset,
                                compatible_predicates=compat_fwd,
                            )
                        )
                        if len(candidates) >= max_candidates:
                            return candidates

                # Reverse order (e2 -> e1) for passive constructions like "program dilaksanakan oleh pemerintah"
                compat_rev = registry.compatible_predicates(e2.entity_type, e1.entity_type)
                if compat_rev:
                    key_rev = (e2.entity_id, e1.entity_id, sent.sentence_id)
                    if key_rev not in seen_pairs:
                        seen_pairs.add(key_rev)
                        candidates.append(
                            RelationCandidatePair(
                                subject=e2,
                                object=e1,
                                sentence_id=sent.sentence_id,
                                sentence_text=sent.text,
                                sentence_start=sent.start_offset,
                                sentence_end=sent.end_offset,
                                compatible_predicates=compat_rev,
                            )
                        )
                        if len(candidates) >= max_candidates:
                            return candidates

    return candidates

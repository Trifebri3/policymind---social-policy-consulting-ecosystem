"""Deterministic rule-based and dictionary-based NER for Indonesian and English."""

from dataclasses import dataclass
import re

from app.nlp.ner.entity_dictionary import (
    CURATED_DICTIONARY,
    ENTITY_DICTIONARY_VERSION,
    PATTERN_RULES,
)
from app.nlp.ner.entity_registry import EntityRegistry


@dataclass(frozen=True)
class RawEntityMatch:
    """Raw extracted entity span before normalization and ID assignment."""

    text: str
    entity_type: str
    start_offset: int
    end_offset: int
    extraction_method: str
    confidence: float | None
    dictionary_version: str | None
    rule_id: str | None


def _iter_sentence_spans(text: str) -> list[tuple[int, int]]:
    """Return (start, end) character spans for sentences without altering source offsets."""
    spans: list[tuple[int, int]] = []
    start = 0
    for match in re.finditer(r"[.!?]+(?:\s+|$)|\n{2,}", text):
        end = match.end()
        if text[start:end].strip():
            spans.append((start, end))
        start = end
    if start < len(text) and text[start:].strip():
        spans.append((start, len(text)))
    return spans or [(0, len(text))]


class RuleBasedNER:
    """Sentence-aware rule-based and curated-dictionary NER engine."""

    def __init__(self, registry: EntityRegistry) -> None:
        self._registry = registry
        self._dict_patterns: list[tuple[str, str, re.Pattern[str], str]] = []
        for idx, entry in enumerate(CURATED_DICTIONARY, start=1):
            pattern = re.compile(rf"\b{re.escape(entry.term)}\b", re.IGNORECASE)
            self._dict_patterns.append((f"DICT-{idx:03d}", entry.entity_type, pattern, entry.language))

    def extract(self, text: str, language: str = "unknown") -> list[RawEntityMatch]:
        """Extract entities using deterministic patterns and curated dictionaries.

        Confidence is strictly None because rule-based matches do not provide calibrated probabilities.
        """
        if not text or not text.strip():
            return []

        matches: list[RawEntityMatch] = []
        for sent_start, sent_end in _iter_sentence_spans(text):
            sentence = text[sent_start:sent_end]

            for rule in PATTERN_RULES:
                if not self._registry.is_valid(rule.entity_type):
                    continue
                for m in rule.pattern.finditer(sentence):
                    abs_start = sent_start + m.start()
                    abs_end = sent_start + m.end()
                    matches.append(
                        RawEntityMatch(
                            text=text[abs_start:abs_end],
                            entity_type=rule.entity_type,
                            start_offset=abs_start,
                            end_offset=abs_end,
                            extraction_method="rule_based",
                            confidence=None,
                            dictionary_version=ENTITY_DICTIONARY_VERSION,
                            rule_id=rule.rule_id,
                        )
                    )

            for dict_id, entity_type, pattern, entry_lang in self._dict_patterns:
                if not self._registry.is_valid(entity_type):
                    continue
                if language in {"id", "en"} and entry_lang not in {"both", language}:
                    # Allow cross-language matches only for bilingual terms; skip language-specific mismatches
                    continue
                for m in pattern.finditer(sentence):
                    abs_start = sent_start + m.start()
                    abs_end = sent_start + m.end()
                    matches.append(
                        RawEntityMatch(
                            text=text[abs_start:abs_end],
                            entity_type=entity_type,
                            start_offset=abs_start,
                            end_offset=abs_end,
                            extraction_method="rule_based",
                            confidence=None,
                            dictionary_version=ENTITY_DICTIONARY_VERSION,
                            rule_id=dict_id,
                        )
                    )

        return matches

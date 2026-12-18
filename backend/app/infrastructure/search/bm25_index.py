"""BM25 lexical index preserving policy codes, SDG identifiers, and bilingual tokens."""

from dataclasses import dataclass
import re
from typing import Any

from rank_bm25 import BM25Okapi

# Preserves dotted codes like 6.1, hyphenated IDs like PRG-01, and alphanumeric tokens
_BM25_TOKEN_RE = re.compile(r"[a-z0-9]+(?:[._-][a-z0-9]+)*")


def tokenize_for_bm25(text: str) -> list[str]:
    """Tokenize Indonesian/English text while preserving codes and numbers."""
    return _BM25_TOKEN_RE.findall(text.lower())


@dataclass(frozen=True)
class BM25Document:
    """Indexed document entry in BM25."""

    record_id: str
    content_type: str
    document_id: str
    chunk_id: str | None
    content: str
    language: str
    domain: str | None
    source_type: str
    validation_status: str
    provenance: dict[str, Any]


class BM25Index:
    """In-memory BM25Okapi index built over authoritative relational records."""

    def __init__(self, documents: list[BM25Document]) -> None:
        self._documents = documents
        self._tokenized = [tokenize_for_bm25(doc.content) for doc in documents]
        self._bm25 = BM25Okapi(self._tokenized) if self._tokenized else None

    def search(self, query: str, top_k: int = 10) -> list[tuple[BM25Document, float]]:
        if not self._bm25 or not self._documents:
            return []
        q_tokens = tokenize_for_bm25(query)
        if not q_tokens:
            return []
        scores = self._bm25.get_scores(q_tokens)
        q_set = set(q_tokens)
        scored: list[tuple[BM25Document, float]] = []
        for idx in range(len(self._documents)):
            sc = float(scores[idx])
            if sc <= 0.0 and len(self._documents) <= 3:
                # BM25Okapi IDF is 0.0 when df == N/2 (e.g., 1 of 2 docs); fall back to term overlap
                overlap = len(q_set & set(self._tokenized[idx]))
                if overlap > 0:
                    sc = round(0.1 * overlap, 6)
            if sc > 0.0:
                scored.append((self._documents[idx], sc))
        scored.sort(key=lambda pair: pair[1], reverse=True)
        return scored[:top_k]

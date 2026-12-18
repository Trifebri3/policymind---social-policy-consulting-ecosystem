"""Model-aware text preprocessing for embedding queries and passages."""

from app.nlp.preprocessing.normalizer import normalize_text
from app.schemas.nlp.embedding import EmbeddingModelInfo


def format_for_embedding(
    text: str,
    model: EmbeddingModelInfo,
    is_query: bool = False,
) -> str:
    """Apply required model prefix (e.g., E5 query:/passage:) without mutating original text."""
    cleaned = normalize_text(text)
    prefix = model.query_prefix if is_query else model.document_prefix
    return f"{prefix}{cleaned}" if prefix else cleaned

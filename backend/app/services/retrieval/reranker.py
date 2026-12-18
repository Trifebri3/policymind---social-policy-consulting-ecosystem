"""Cross-encoder reranker interface with explicit unavailable-model fallback."""

from abc import ABC, abstractmethod
import importlib.util
from typing import Any

from app.schemas.nlp.retrieval import RetrievalResultItem


class RerankerInterface(ABC):
    """Abstract interface for candidate rerankers."""

    @abstractmethod
    def status(self) -> dict[str, Any]:
        """Report reranker availability, model name, and limitations."""

    @abstractmethod
    def rerank(
        self,
        query: str,
        candidates: list[RetrievalResultItem],
        top_k: int = 10,
        candidate_limit: int = 30,
    ) -> tuple[list[RetrievalResultItem], str | None]:
        """Rerank retrieved candidates and return (results, optional_warning)."""


class CrossEncoderReranker(RerankerInterface):
    """Optional local multilingual Cross-Encoder reranker with explicit fallback."""

    def __init__(self, model_name: str = "BAAI/bge-reranker-v2-m3", version: str = "1.0.0") -> None:
        self._model_name = model_name
        self._version = version
        self._available = importlib.util.find_spec("sentence_transformers") is not None
        self._model: Any = None

    def status(self) -> dict[str, Any]:
        if not self._available:
            return {
                "backend": "cross_encoder",
                "model": self._model_name,
                "version": self._version,
                "available": False,
                "limitation": "sentence-transformers is not installed; falling back to initial ranking without reranking.",
            }
        return {
            "backend": "cross_encoder",
            "model": self._model_name,
            "version": self._version,
            "available": True,
            "limitation": None,
        }

    def rerank(
        self,
        query: str,
        candidates: list[RetrievalResultItem],
        top_k: int = 10,
        candidate_limit: int = 30,
    ) -> tuple[list[RetrievalResultItem], str | None]:
        limited = candidates[:candidate_limit]
        if not limited:
            return [], None

        if not self._available:
            return (
                limited[:top_k],
                "Cross-encoder reranker unavailable; returning initial ranked candidates without reranking.",
            )

        from sentence_transformers import CrossEncoder

        if self._model is None:
            self._model = CrossEncoder(self._model_name)

        pairs = [(query, c.content) for c in limited]
        scores = self._model.predict(pairs)
        paired = sorted(zip(limited, scores), key=lambda x: float(x[1]), reverse=True)[:top_k]

        reranked: list[RetrievalResultItem] = []
        for idx, (item, sc) in enumerate(paired, start=1):
            reranked.append(
                item.model_copy(
                    update={
                        "rank": idx,
                        "score": round(float(sc), 6),
                        "rerank_score": round(float(sc), 6),
                        "retrieval_source": f"reranked:{self._model_name}@{self._version}",
                    }
                )
            )
        return reranked, None

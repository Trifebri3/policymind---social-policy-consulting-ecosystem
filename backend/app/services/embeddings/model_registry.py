"""Versioned registry for local multilingual embedding models."""

import importlib.util

from app.schemas.nlp.embedding import EmbeddingModelInfo, EmbeddingModelsResponse

_HAS_SENTENCE_TRANSFORMERS = importlib.util.find_spec("sentence_transformers") is not None

DEFAULT_EMBEDDING_MODELS: tuple[EmbeddingModelInfo, ...] = (
    EmbeddingModelInfo(
        model_id="multilingual-e5-small-v1",
        model_name="intfloat/multilingual-e5-small",
        provider="sentence-transformers",
        model_type="dense_bi_encoder",
        language_support=["id", "en", "multilingual"],
        embedding_dimension=384,
        normalize_embeddings=True,
        query_prefix="query: ",
        document_prefix="passage: ",
        version="1.0.0",
        local_model_path=None,
        active_status=True,
        is_available=_HAS_SENTENCE_TRANSFORMERS,
    ),
    EmbeddingModelInfo(
        model_id="bge-m3-v1",
        model_name="BAAI/bge-m3",
        provider="sentence-transformers",
        model_type="dense_bi_encoder",
        language_support=["id", "en", "multilingual"],
        embedding_dimension=1024,
        normalize_embeddings=True,
        query_prefix="",
        document_prefix="",
        version="1.0.0",
        local_model_path=None,
        active_status=False,
        is_available=_HAS_SENTENCE_TRANSFORMERS,
    ),
)


class EmbeddingModelRegistry:
    """Manages embedding model specifications, prefixes, dimensions, and versions."""

    def __init__(self, models: tuple[EmbeddingModelInfo, ...] = DEFAULT_EMBEDDING_MODELS) -> None:
        self._models: dict[str, EmbeddingModelInfo] = {m.model_id: m for m in models}

    def get(self, model_id: str | None = None) -> EmbeddingModelInfo:
        if model_id is None:
            for m in self._models.values():
                if m.active_status:
                    return m
            return next(iter(self._models.values()))
        model = self._models.get(model_id)
        if model is None:
            raise KeyError(f"Embedding model '{model_id}' is not registered.")
        return model

    def register(self, model: EmbeddingModelInfo) -> None:
        self._models[model.model_id] = model

    def list_models(self) -> EmbeddingModelsResponse:
        active = self.get(None)
        return EmbeddingModelsResponse(
            models=list(self._models.values()),
            active_model_id=active.model_id,
        )

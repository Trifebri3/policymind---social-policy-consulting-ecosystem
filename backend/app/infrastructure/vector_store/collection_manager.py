"""Qdrant collection lifecycle and dimension-compatibility validation."""

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams


class VectorDimensionError(ValueError):
    """Raised when a collection has an incompatible vector dimension."""


class CollectionManager:
    """Manages Qdrant collection creation, validation, and safe rebuilds."""

    def __init__(self, client: QdrantClient, collection_name: str) -> None:
        self._client = client
        self._collection_name = collection_name

    @property
    def collection_name(self) -> str:
        return self._collection_name

    def exists(self, name: str | None = None) -> bool:
        target = name or self._collection_name
        cols = self._client.get_collections().collections
        return any(c.name == target for c in cols)

    def ensure_collection(self, dimension: int, name: str | None = None) -> None:
        target = name or self._collection_name
        if self.exists(target):
            info = self._client.get_collection(target)
            existing_size = info.config.params.vectors.size  # type: ignore[union-attr]
            if existing_size != dimension:
                raise VectorDimensionError(
                    f"Collection '{target}' has dimension {existing_size}, "
                    f"cannot mix with dimension {dimension}. Trigger an index rebuild."
                )
            return

        self._client.create_collection(
            collection_name=target,
            vectors_config=VectorParams(size=dimension, distance=Distance.COSINE),
        )

    def recreate_collection(self, dimension: int, name: str | None = None) -> None:
        target = name or self._collection_name
        if self.exists(target):
            self._client.delete_collection(target)
        self._client.create_collection(
            collection_name=target,
            vectors_config=VectorParams(size=dimension, distance=Distance.COSINE),
        )

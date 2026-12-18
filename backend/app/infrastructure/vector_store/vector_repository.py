"""Qdrant vector repository for upserts, filtered similarity search, deletion, and statistics."""

from dataclasses import dataclass
from typing import Any
import uuid

from qdrant_client import QdrantClient
from qdrant_client.models import FieldCondition, Filter, MatchAny, MatchValue, PointStruct

from app.infrastructure.vector_store.collection_manager import CollectionManager


@dataclass(frozen=True)
class VectorPoint:
    """Vector point with deterministic ID and governance payload."""

    point_id: str
    vector: list[float]
    payload: dict[str, Any]


def _to_qdrant_uuid(point_id: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, point_id))


def _build_qdrant_filter(filters: dict[str, Any] | None) -> Filter | None:
    if not filters:
        return None
    must: list[FieldCondition] = []
    for key, val in filters.items():
        if val is None:
            continue
        if isinstance(val, list):
            if not val:
                continue
            must.append(FieldCondition(key=key, match=MatchAny(any=val)))
        else:
            must.append(FieldCondition(key=key, match=MatchValue(value=val)))
    return Filter(must=must) if must else None


class VectorRepository:
    """Abstraction over QdrantClient for vector storage and filtered similarity search."""

    def __init__(self, client: QdrantClient, collection_name: str) -> None:
        self._client = client
        self._collection_name = collection_name
        self._collections = CollectionManager(client, collection_name)

    def ensure_collection(self, dimension: int) -> None:
        self._collections.ensure_collection(dimension)

    def recreate_collection(self, dimension: int) -> None:
        self._collections.recreate_collection(dimension)

    def upsert_points(self, points: list[VectorPoint], collection_name: str | None = None) -> None:
        if not points:
            return
        target = collection_name or self._collection_name
        structs = [
            PointStruct(
                id=_to_qdrant_uuid(p.point_id),
                vector=p.vector,
                payload={**p.payload, "_point_id": p.point_id},
            )
            for p in points
        ]
        self._client.upsert(collection_name=target, points=structs)

    def delete_by_record_id(self, record_id: str) -> None:
        if not self._collections.exists():
            return
        self._client.delete(
            collection_name=self._collection_name,
            points_selector=Filter(
                must=[FieldCondition(key="record_id", match=MatchValue(value=record_id))]
            ),
        )

    def search(
        self,
        query_vector: list[float],
        filters: dict[str, Any] | None = None,
        top_k: int = 10,
    ) -> list[tuple[dict[str, Any], float]]:
        if not self._collections.exists():
            return []
        q_filter = _build_qdrant_filter(filters)
        response = self._client.query_points(
            collection_name=self._collection_name,
            query=query_vector,
            query_filter=q_filter,
            limit=top_k,
            with_payload=True,
        )
        return [
            (dict(hit.payload or {}), float(hit.score))
            for hit in response.points
        ]

    def get_statistics(self) -> dict[str, Any]:
        if not self._collections.exists():
            return {"connected": True, "points_count": 0, "vector_dimension": None}
        info = self._client.get_collection(self._collection_name)
        return {
            "connected": True,
            "points_count": info.points_count,
            "vector_dimension": info.config.params.vectors.size,  # type: ignore[union-attr]
        }

"""Knowledge Graph Relationship Registry aligned with Sprint 3D taxonomy."""

GRAPH_RELATIONSHIP_REGISTRY_VERSION = "1.0.0"

GRAPH_RELATIONSHIP_TYPES: tuple[str, ...] = (
    "CAUSES",
    "MAY_CONTRIBUTE_TO",
    "ASSOCIATED_WITH",
    "AFFECTS",
    "EXACERBATES",
    "MITIGATES",
    "DEPENDS_ON",
    "TARGETS",
    "ALIGNED_WITH",
    "IMPLEMENTED_BY",
    "SUPPORTED_BY",
    "LOCATED_IN",
    "MENTIONS",
)


class GraphRelationshipRegistry:
    """Validates Knowledge Graph relationship types and prevents unsafe causal upgrades."""

    def __init__(self) -> None:
        self._types = set(GRAPH_RELATIONSHIP_TYPES)

    @property
    def relationship_types(self) -> list[str]:
        return list(GRAPH_RELATIONSHIP_TYPES)

    def is_valid(self, relationship_type: str) -> bool:
        return relationship_type.strip().upper() in self._types

    def validate(self, relationship_type: str) -> str:
        canonical = relationship_type.strip().upper()
        if canonical not in self._types:
            raise ValueError(f"Unknown Knowledge Graph relationship_type: '{relationship_type}'")
        return canonical

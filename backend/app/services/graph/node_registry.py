"""Knowledge Graph Node Registry aligned with Sprint 3C entity taxonomy."""

NODE_REGISTRY_VERSION = "1.0.0"

NODE_TYPES: tuple[str, ...] = (
    "Issue",
    "Cause",
    "Impact",
    "Entity",
    "Location",
    "Domain",
    "SDG",
    "Policy",
    "Program",
    "Intervention",
    "Claim",
    "Evidence",
    "Indicator",
    "Document",
)

# Maps Sprint 3C NER entity types to Knowledge Graph node labels without duplication
ENTITY_TYPE_TO_NODE_TYPE: dict[str, str] = {
    "ISSUE": "Issue",
    "CAUSE": "Cause",
    "IMPACT": "Impact",
    "ORGANIZATION": "Entity",
    "GOVERNMENT": "Entity",
    "POPULATION_GROUP": "Entity",
    "RESOURCE": "Entity",
    "TIME_PERIOD": "Entity",
    "LOCATION": "Location",
    "SDG": "SDG",
    "POLICY": "Policy",
    "PROGRAM": "Program",
    "INTERVENTION": "Intervention",
    "INDICATOR": "Indicator",
}


class NodeRegistry:
    """Validates and maps Knowledge Graph node labels."""

    def __init__(self) -> None:
        self._types = set(NODE_TYPES)

    @property
    def node_types(self) -> list[str]:
        return list(NODE_TYPES)

    def is_valid(self, node_type: str) -> bool:
        return node_type in self._types

    def validate(self, node_type: str) -> str:
        if node_type not in self._types:
            raise ValueError(f"Unknown Knowledge Graph node_type: '{node_type}'")
        return node_type

    def map_entity_type(self, entity_type: str) -> str:
        return ENTITY_TYPE_TO_NODE_TYPE.get(entity_type.strip().upper(), "Entity")

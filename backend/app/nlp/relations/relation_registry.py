"""Centralized, extensible relation taxonomy registry for POLICYMIND."""

from app.schemas.nlp.relation import RelationTypeDefinition, RelationTypeRegistryResponse

RELATION_REGISTRY_VERSION = "1.0.0"

_CAUSAL_SUBJ = ["CAUSE", "ISSUE", "POLICY", "PROGRAM", "INTERVENTION", "IMPACT", "RESOURCE"]
_CAUSAL_OBJ = ["ISSUE", "IMPACT", "INDICATOR", "POPULATION_GROUP", "ENVIRONMENT", "ECONOMY"]
_ALL_ISSUES_IMPACTS = ["ISSUE", "CAUSE", "IMPACT", "INDICATOR", "POLICY", "PROGRAM", "INTERVENTION", "POPULATION_GROUP"]

INITIAL_RELATIONS: tuple[RelationTypeDefinition, ...] = (
    RelationTypeDefinition(
        relation_type="CAUSES",
        description="Direct causal claim expressed in source text (X causes Y).",
        valid_subject_types=["CAUSE", "ISSUE", "POLICY", "PROGRAM", "INTERVENTION", "IMPACT"],
        valid_object_types=["ISSUE", "IMPACT", "INDICATOR", "POPULATION_GROUP"],
        directionality="directed",
        semantic_category="causal_claim",
    ),
    RelationTypeDefinition(
        relation_type="MAY_CONTRIBUTE_TO",
        description="Tentative or hedged causal contribution claim (X may contribute to Y).",
        valid_subject_types=["CAUSE", "ISSUE", "POLICY", "PROGRAM", "INTERVENTION", "IMPACT"],
        valid_object_types=["ISSUE", "IMPACT", "INDICATOR", "POPULATION_GROUP"],
        directionality="directed",
        semantic_category="causal_claim",
    ),
    RelationTypeDefinition(
        relation_type="MAY_INCREASE",
        description="Tentative claim that X may increase Y.",
        valid_subject_types=["CAUSE", "ISSUE", "POLICY", "PROGRAM", "INTERVENTION", "IMPACT", "RESOURCE"],
        valid_object_types=["ISSUE", "IMPACT", "INDICATOR"],
        directionality="directed",
        semantic_category="causal_claim",
    ),
    RelationTypeDefinition(
        relation_type="MAY_REDUCE",
        description="Tentative claim that X may reduce Y.",
        valid_subject_types=["CAUSE", "ISSUE", "POLICY", "PROGRAM", "INTERVENTION", "IMPACT", "RESOURCE"],
        valid_object_types=["ISSUE", "IMPACT", "INDICATOR"],
        directionality="directed",
        semantic_category="causal_claim",
    ),
    RelationTypeDefinition(
        relation_type="MAY_WORSEN",
        description="Tentative claim that X may worsen Y.",
        valid_subject_types=["CAUSE", "ISSUE", "IMPACT"],
        valid_object_types=["ISSUE", "IMPACT", "INDICATOR", "POPULATION_GROUP"],
        directionality="directed",
        semantic_category="causal_claim",
    ),
    RelationTypeDefinition(
        relation_type="ASSOCIATED_WITH",
        description="Non-causal association or co-occurrence reported between two concepts.",
        valid_subject_types=_ALL_ISSUES_IMPACTS + ["ORGANIZATION", "GOVERNMENT", "LOCATION", "SDG"],
        valid_object_types=_ALL_ISSUES_IMPACTS + ["ORGANIZATION", "GOVERNMENT", "LOCATION", "SDG"],
        directionality="undirected",
        semantic_category="association",
    ),
    RelationTypeDefinition(
        relation_type="AFFECTS",
        description="Reported effect or influence of X on Y.",
        valid_subject_types=["CAUSE", "ISSUE", "POLICY", "PROGRAM", "INTERVENTION", "RESOURCE"],
        valid_object_types=["ISSUE", "IMPACT", "INDICATOR", "POPULATION_GROUP", "LOCATION"],
        directionality="directed",
        semantic_category="impact",
    ),
    RelationTypeDefinition(
        relation_type="EXACERBATES",
        description="X worsens or intensifies Y.",
        valid_subject_types=["CAUSE", "ISSUE", "IMPACT"],
        valid_object_types=["ISSUE", "IMPACT", "INDICATOR", "POPULATION_GROUP"],
        directionality="directed",
        semantic_category="impact",
    ),
    RelationTypeDefinition(
        relation_type="MITIGATES",
        description="X reduces or mitigates Y.",
        valid_subject_types=["POLICY", "PROGRAM", "INTERVENTION", "RESOURCE", "GOVERNMENT", "ORGANIZATION"],
        valid_object_types=["ISSUE", "CAUSE", "IMPACT"],
        directionality="directed",
        semantic_category="intervention",
    ),
    RelationTypeDefinition(
        relation_type="DEPENDS_ON",
        description="X depends on Y for execution or outcome.",
        valid_subject_types=["ISSUE", "IMPACT", "PROGRAM", "INTERVENTION", "INDICATOR"],
        valid_object_types=["RESOURCE", "POLICY", "PROGRAM", "INTERVENTION", "GOVERNMENT", "LOCATION"],
        directionality="directed",
        semantic_category="dependency",
    ),
    RelationTypeDefinition(
        relation_type="IMPLEMENTED_BY",
        description="Program, policy, or intervention implemented by an actor.",
        valid_subject_types=["PROGRAM", "POLICY", "INTERVENTION"],
        valid_object_types=["GOVERNMENT", "ORGANIZATION"],
        directionality="directed",
        semantic_category="governance",
    ),
    RelationTypeDefinition(
        relation_type="TARGETS",
        description="Program, policy, or intervention targets a population group, issue, or location.",
        valid_subject_types=["PROGRAM", "POLICY", "INTERVENTION", "GOVERNMENT", "ORGANIZATION"],
        valid_object_types=["POPULATION_GROUP", "ISSUE", "LOCATION", "SDG", "INDICATOR"],
        directionality="directed",
        semantic_category="targeting",
    ),
    RelationTypeDefinition(
        relation_type="ALIGNED_WITH",
        description="Policy or program is aligned with an SDG or higher-level policy.",
        valid_subject_types=["POLICY", "PROGRAM", "INTERVENTION"],
        valid_object_types=["SDG", "POLICY", "PROGRAM"],
        directionality="undirected",
        semantic_category="alignment",
    ),
    RelationTypeDefinition(
        relation_type="SUPPORTED_BY",
        description="Claim, policy, or program is supported by a resource or evidence.",
        valid_subject_types=["POLICY", "PROGRAM", "INTERVENTION", "ISSUE"],
        valid_object_types=["RESOURCE", "INDICATOR", "ORGANIZATION", "GOVERNMENT"],
        directionality="directed",
        semantic_category="evidence",
    ),
    RelationTypeDefinition(
        relation_type="LOCATED_IN",
        description="Actor, program, issue, or population located in a geographic area.",
        valid_subject_types=["GOVERNMENT", "ORGANIZATION", "PROGRAM", "POPULATION_GROUP", "ISSUE", "IMPACT", "INTERVENTION"],
        valid_object_types=["LOCATION"],
        directionality="directed",
        semantic_category="spatial",
    ),
)


class UnknownRelationTypeError(ValueError):
    """Raised when a relation type is not registered in RelationRegistry."""

    def __init__(self, relation_type: str) -> None:
        self.relation_type = relation_type
        super().__init__(f"Unknown relation type: '{relation_type}'")


class RelationRegistry:
    """Manages canonical POLICYMIND relation types and entity-type compatibility."""

    def __init__(
        self,
        relations: tuple[RelationTypeDefinition, ...] = INITIAL_RELATIONS,
        version: str = RELATION_REGISTRY_VERSION,
    ) -> None:
        self.version = version
        self._relations: dict[str, RelationTypeDefinition] = {r.relation_type: r for r in relations}

    @property
    def relation_names(self) -> list[str]:
        return list(self._relations.keys())

    def get(self, relation_type: str) -> RelationTypeDefinition | None:
        return self._relations.get(relation_type.strip().upper())

    def is_valid(self, relation_type: str) -> bool:
        return relation_type.strip().upper() in self._relations

    def validate(self, relation_type: str) -> str:
        canonical = relation_type.strip().upper()
        if canonical not in self._relations:
            raise UnknownRelationTypeError(relation_type)
        return canonical

    def is_compatible(self, relation_type: str, subject_type: str, object_type: str) -> bool:
        defn = self.get(relation_type)
        if defn is None:
            return False
        return (
            subject_type in defn.valid_subject_types
            and object_type in defn.valid_object_types
        )

    def compatible_predicates(self, subject_type: str, object_type: str) -> list[str]:
        return [
            name
            for name, defn in self._relations.items()
            if subject_type in defn.valid_subject_types and object_type in defn.valid_object_types
        ]

    def to_response(self) -> RelationTypeRegistryResponse:
        return RelationTypeRegistryResponse(
            version=self.version,
            relations=list(self._relations.values()),
        )


def get_default_relation_registry() -> RelationRegistry:
    """Return RelationRegistry initialized with POLICYMIND's relation taxonomy."""
    return RelationRegistry()

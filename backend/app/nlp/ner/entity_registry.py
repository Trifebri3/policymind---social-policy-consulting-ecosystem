"""Centralized, extensible 14-category entity type registry for POLICYMIND NER."""

from app.schemas.nlp.entity import EntityTypeDefinition, EntityTypeRegistryResponse

ENTITY_REGISTRY_VERSION = "1.0.0"

INITIAL_ENTITY_TYPES: tuple[EntityTypeDefinition, ...] = (
    EntityTypeDefinition(name="ISSUE", code="ISS", description="Isu pembangunan atau permasalahan kebijakan."),
    EntityTypeDefinition(name="CAUSE", code="CAU", description="Faktor penyebab atau pemicu persoalan pembangunan."),
    EntityTypeDefinition(name="IMPACT", code="IMP", description="Dampak atau konsekuensi yang timbul."),
    EntityTypeDefinition(name="ORGANIZATION", code="ORG", description="Organisasi non-pemerintah, kelompok masyarakat, lembaga internasional, atau badan usaha."),
    EntityTypeDefinition(name="GOVERNMENT", code="GOV", description="Institusi, kementerian, dinas, atau pemerintah daerah."),
    EntityTypeDefinition(name="LOCATION", code="LOC", description="Wilayah geografis atau administratif."),
    EntityTypeDefinition(name="POLICY", code="POL", description="Regulasi, undang-undang, peraturan, atau dokumen kebijakan."),
    EntityTypeDefinition(name="PROGRAM", code="PRG", description="Program pembangunan atau rencana aksi terstruktur."),
    EntityTypeDefinition(name="POPULATION_GROUP", code="POP", description="Kelompok masyarakat atau populasi terdampak/sasaran."),
    EntityTypeDefinition(name="SDG", code="SDG", description="Tujuan Pembangunan Berkelanjutan (Sustainable Development Goals)."),
    EntityTypeDefinition(name="INDICATOR", code="IND", description="Indikator kuantitatif atau kualitatif pembangunan."),
    EntityTypeDefinition(name="INTERVENTION", code="INT", description="Tindakan atau bentuk intervensi kebijakan/program."),
    EntityTypeDefinition(name="RESOURCE", code="RES", description="Sumber daya anggaran, dana, infrastruktur, atau tenaga."),
    EntityTypeDefinition(name="TIME_PERIOD", code="TMP", description="Tahun, rentang waktu, kuartal, atau periode anggaran."),
)


class UnknownEntityTypeError(ValueError):
    """Raised when an entity type is not registered in EntityRegistry."""

    def __init__(self, entity_type: str) -> None:
        self.entity_type = entity_type
        super().__init__(f"Unknown entity type: '{entity_type}'")


class EntityRegistry:
    """Manages canonical POLICYMIND entity types and supports safe extension."""

    def __init__(
        self,
        entity_types: tuple[EntityTypeDefinition, ...] = INITIAL_ENTITY_TYPES,
        version: str = ENTITY_REGISTRY_VERSION,
    ) -> None:
        self.version = version
        self._types: dict[str, EntityTypeDefinition] = {et.name: et for et in entity_types}

    @property
    def type_names(self) -> list[str]:
        return list(self._types.keys())

    def is_valid(self, entity_type: str) -> bool:
        return entity_type.strip().upper() in self._types

    def validate(self, entity_type: str) -> str:
        canonical = entity_type.strip().upper()
        if canonical not in self._types:
            raise UnknownEntityTypeError(entity_type)
        return canonical

    def register_type(self, definition: EntityTypeDefinition) -> None:
        canonical = definition.name.strip().upper()
        if not canonical:
            raise ValueError("Entity type name cannot be empty.")
        if canonical in self._types:
            raise ValueError(f"Entity type '{canonical}' is already registered.")
        self._types[canonical] = EntityTypeDefinition(
            name=canonical,
            code=definition.code.strip().upper(),
            description=definition.description,
        )

    def to_response(self) -> EntityTypeRegistryResponse:
        return EntityTypeRegistryResponse(
            version=self.version,
            entity_types=list(self._types.values()),
        )


def get_default_entity_registry() -> EntityRegistry:
    """Return EntityRegistry initialized with the 14 POLICYMIND entity types."""
    return EntityRegistry()

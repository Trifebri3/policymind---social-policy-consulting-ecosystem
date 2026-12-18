"""Centralized, extensible label registry for POLICYMIND development issue domains."""

from app.schemas.nlp.classification import LabelDefinition, LabelRegistryResponse

LABEL_REGISTRY_VERSION = "1.0.0"

INITIAL_LABELS: tuple[LabelDefinition, ...] = (
    LabelDefinition(
        name="environment",
        code="ENV",
        description="Lingkungan dan ekosistem (degradasi lahan, konservasi, polusi, keanekaragaman hayati).",
    ),
    LabelDefinition(
        name="economy",
        code="ECO",
        description="Ekonomi dan mata pencaharian (pendapatan, UMKM, lapangan kerja, kerentanan ekonomi).",
    ),
    LabelDefinition(
        name="health",
        code="HLT",
        description="Kesehatan masyarakat (stunting, layanan medis, sanitasi, penyakit menular).",
    ),
    LabelDefinition(
        name="education",
        code="EDU",
        description="Pendidikan (akses sekolah, literasi, pelatihan vokasi, kualitas guru).",
    ),
    LabelDefinition(
        name="food_security",
        code="FOD",
        description="Ketahanan pangan (produksi pertanian, irigasi, distribusi pangan, gizi).",
    ),
    LabelDefinition(
        name="governance",
        code="GOV",
        description="Tata kelola (regulasi daerah, transparansi anggaran, akuntabilitas birokrasi).",
    ),
    LabelDefinition(
        name="climate",
        code="CLM",
        description="Perubahan iklim (adaptasi iklim, mitigasi emisi, bencana hidrometeorologi).",
    ),
    LabelDefinition(
        name="social",
        code="SOC",
        description="Persoalan sosial (kemiskinan, perlindungan sosial, kesenjangan, kelompok rentan).",
    ),
)


class UnknownLabelError(ValueError):
    """Raised when one or more labels are not registered in LabelRegistry."""

    def __init__(self, unknown_labels: list[str]) -> None:
        self.unknown_labels = unknown_labels
        super().__init__(f"Unknown classification label(s): {', '.join(unknown_labels)}")


class LabelRegistry:
    """Manages stable multi-label domain definitions and binary indicator encoding."""

    def __init__(
        self,
        labels: tuple[LabelDefinition, ...] = INITIAL_LABELS,
        version: str = LABEL_REGISTRY_VERSION,
    ) -> None:
        self.version = version
        self._labels: dict[str, LabelDefinition] = {}
        for item in labels:
            self._labels[item.name] = item

    @property
    def label_names(self) -> list[str]:
        """Return ordered list of registered canonical label names."""
        return list(self._labels.keys())

    def get(self, name: str) -> LabelDefinition | None:
        return self._labels.get(name)

    def register_label(self, label: LabelDefinition) -> None:
        """Register an additional domain label without breaking existing pipeline."""
        canonical = label.name.strip().lower()
        if not canonical:
            raise ValueError("Label name cannot be empty.")
        if canonical in self._labels:
            raise ValueError(f"Label '{canonical}' is already registered.")
        self._labels[canonical] = LabelDefinition(
            name=canonical,
            code=label.code.upper(),
            description=label.description,
        )

    def validate_labels(self, labels: list[str]) -> list[str]:
        """Normalize and validate a list of labels, preserving order and uniqueness."""
        normalized: list[str] = []
        unknown: list[str] = []
        for raw in labels:
            name = raw.strip().lower()
            if not name:
                continue
            if name not in self._labels:
                if name not in unknown:
                    unknown.append(name)
            elif name not in normalized:
                normalized.append(name)

        if unknown:
            raise UnknownLabelError(unknown)
        return normalized

    def to_response(self) -> LabelRegistryResponse:
        return LabelRegistryResponse(version=self.version, labels=list(self._labels.values()))


def get_default_label_registry() -> LabelRegistry:
    """Return a LabelRegistry initialized with the 8 core POLICYMIND domains."""
    return LabelRegistry()

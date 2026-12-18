"""Base interfaces and result containers for text extractors."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from app.nlp.ingestion.document_loader import IngestedDocument
from app.schemas.nlp.document import ExtractedSegment


@dataclass
class ExtractionOutput:
    """Structured output produced by a format-specific extractor."""

    segments: list[ExtractedSegment] = field(default_factory=list)
    page_count: int | None = None
    ocr_required_pages: list[int] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    extraction_status: str = "extracted"


class BaseExtractor(ABC):
    """Abstract base class for independent document format extractors."""

    method_name: str = "base"

    @abstractmethod
    def extract(self, doc: IngestedDocument) -> ExtractionOutput:
        """Extract text segments with structural provenance from an ingested document."""

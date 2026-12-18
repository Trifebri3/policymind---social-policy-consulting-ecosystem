"""Extractor factory routing each supported format to its independent extractor."""

from app.nlp.extraction.base import BaseExtractor, ExtractionOutput
from app.nlp.extraction.docx_extractor import DocxExtractor
from app.nlp.extraction.html_extractor import HtmlExtractor
from app.nlp.extraction.pdf_extractor import PdfExtractor
from app.nlp.extraction.tabular_extractor import TabularExtractor
from app.nlp.extraction.text_extractor import JsonExtractor, PlainTextExtractor

_EXTRACTORS: dict[str, BaseExtractor] = {
    "pdf": PdfExtractor(),
    "docx": DocxExtractor(),
    "html": HtmlExtractor(),
    "csv": TabularExtractor(),
    "xlsx": TabularExtractor(),
    "txt": PlainTextExtractor(),
    "text": PlainTextExtractor(),
    "json": JsonExtractor(),
}


def get_extractor(file_type: str) -> BaseExtractor:
    """Return the extractor instance for a validated file_type."""
    extractor = _EXTRACTORS.get(file_type)
    if extractor is None:
        raise ValueError(f"No extractor registered for file_type='{file_type}'")
    return extractor


__all__ = [
    "BaseExtractor",
    "ExtractionOutput",
    "DocxExtractor",
    "HtmlExtractor",
    "JsonExtractor",
    "PdfExtractor",
    "PlainTextExtractor",
    "TabularExtractor",
    "get_extractor",
]

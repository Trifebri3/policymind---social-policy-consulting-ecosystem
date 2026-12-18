"""Plain text and JSON extractors preserving structural sections and JSON paths."""

import json
import re
from typing import Any

from app.nlp.extraction.base import BaseExtractor, ExtractionOutput
from app.nlp.ingestion.document_loader import IngestedDocument
from app.schemas.nlp.document import ExtractedSegment

_PARAGRAPH_SPLIT_RE = re.compile(r"\n\s*\n+")


class PlainTextExtractor(BaseExtractor):
    """Extract paragraph-level segments from TXT files or direct API text input."""

    method_name = "plain-text"

    def extract(self, doc: IngestedDocument) -> ExtractionOutput:
        decoded = doc.content.decode("utf-8-sig", errors="replace")
        paragraphs = [p.strip() for p in _PARAGRAPH_SPLIT_RE.split(decoded) if p.strip()]
        if not paragraphs:
            return ExtractionOutput(
                segments=[],
                warnings=["Text document is empty."],
                extraction_status="empty",
            )

        segments: list[ExtractedSegment] = []
        for idx, para in enumerate(paragraphs, start=1):
            section_name = f"paragraph:{idx}"
            segments.append(
                ExtractedSegment(
                    document_id=doc.document_id,
                    segment_index=len(segments),
                    text=para,
                    section=section_name,
                    extraction_method=self.method_name,
                    source_location=section_name if doc.file_type == "txt" else f"api:{section_name}",
                    extraction_status="extracted",
                )
            )
        return ExtractionOutput(segments=segments, extraction_status="extracted")


def _walk_json(node: Any, path: str, results: list[tuple[str, str]]) -> None:
    """Recursively extract textual values from JSON while preserving JSONPath."""
    if isinstance(node, dict):
        for key, value in node.items():
            child_path = f"{path}.{key}"
            _walk_json(value, child_path, results)
    elif isinstance(node, list):
        for idx, item in enumerate(node):
            child_path = f"{path}[{idx}]"
            _walk_json(item, child_path, results)
    elif isinstance(node, str):
        cleaned = node.strip()
        if cleaned:
            results.append((path, cleaned))
    elif isinstance(node, (int, float, bool)) and node is not None:
        # Preserve numeric/boolean indicator values alongside their JSON key path
        results.append((path, str(node)))


class JsonExtractor(BaseExtractor):
    """Extract textual values from JSON files while preserving JSON paths."""

    method_name = "json-path"

    def extract(self, doc: IngestedDocument) -> ExtractionOutput:
        try:
            decoded = doc.content.decode("utf-8-sig", errors="replace")
            payload = json.loads(decoded)
        except Exception as exc:
            return ExtractionOutput(
                segments=[],
                warnings=[f"JSON extraction failed: {exc}"],
                extraction_status="failed",
            )

        extracted_pairs: list[tuple[str, str]] = []
        _walk_json(payload, "$", extracted_pairs)

        if not extracted_pairs:
            return ExtractionOutput(
                segments=[],
                warnings=["JSON document contains no extractable textual values."],
                extraction_status="empty",
            )

        segments: list[ExtractedSegment] = []
        for json_path, val in extracted_pairs:
            segments.append(
                ExtractedSegment(
                    document_id=doc.document_id,
                    segment_index=len(segments),
                    text=f"{json_path}: {val}",
                    section=json_path,
                    json_path=json_path,
                    extraction_method=self.method_name,
                    source_location=f"json:{json_path}",
                    extraction_status="extracted",
                )
            )
        return ExtractionOutput(segments=segments, extraction_status="extracted")

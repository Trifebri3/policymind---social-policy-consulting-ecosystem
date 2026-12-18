"""DOCX text extractor preserving paragraph and table document order."""

from collections.abc import Iterator
import io

from docx import Document as DocxDocument
from docx.document import Document as DocxDocumentType
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table
from docx.text.paragraph import Paragraph

from app.nlp.extraction.base import BaseExtractor, ExtractionOutput
from app.nlp.ingestion.document_loader import IngestedDocument
from app.schemas.nlp.document import ExtractedSegment


def _iter_block_items(parent: DocxDocumentType) -> Iterator[Paragraph | Table]:
    """Yield Paragraph and Table objects in exact document body order."""
    body = parent.element.body
    for child in body.iterchildren():
        if isinstance(child, CT_P):
            yield Paragraph(child, parent)
        elif isinstance(child, CT_Tbl):
            yield Table(child, parent)


class DocxExtractor(BaseExtractor):
    """Extract paragraphs and tables from DOCX files in document order."""

    method_name = "python-docx"

    def extract(self, doc: IngestedDocument) -> ExtractionOutput:
        segments: list[ExtractedSegment] = []
        warnings: list[str] = []

        try:
            docx_doc = DocxDocument(io.BytesIO(doc.content))
        except Exception as exc:
            return ExtractionOutput(
                segments=[],
                warnings=[f"DOCX extraction failed: {exc}"],
                extraction_status="failed",
            )

        current_section = "document_body"
        para_idx = 0
        table_idx = 0

        for block in _iter_block_items(docx_doc):
            if isinstance(block, Paragraph):
                text = block.text.strip()
                if not text:
                    continue
                para_idx += 1
                style_name = block.style.name if block.style and block.style.name else ""
                if style_name.lower().startswith("heading"):
                    current_section = text[:120]

                segments.append(
                    ExtractedSegment(
                        document_id=doc.document_id,
                        segment_index=len(segments),
                        text=text,
                        section=current_section,
                        extraction_method=self.method_name,
                        source_location=f"section:{current_section}/paragraph:{para_idx}",
                        extraction_status="extracted",
                    )
                )
            elif isinstance(block, Table):
                table_idx += 1
                rows_text: list[str] = []
                headers: list[str] = []
                for r_idx, row in enumerate(block.rows):
                    cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
                    if not any(cells):
                        continue
                    if r_idx == 0:
                        headers = cells
                        rows_text.append(" | ".join(cells))
                    else:
                        if headers and len(headers) == len(cells):
                            paired = [
                                f"{h or f'col_{i+1}'}: {v}"
                                for i, (h, v) in enumerate(zip(headers, cells))
                                if v
                            ]
                            rows_text.append("; ".join(paired))
                        else:
                            rows_text.append(" | ".join(cells))

                if rows_text:
                    segments.append(
                        ExtractedSegment(
                            document_id=doc.document_id,
                            segment_index=len(segments),
                            text="\n".join(rows_text),
                            section=current_section,
                            extraction_method=self.method_name,
                            source_location=f"section:{current_section}/table:{table_idx}",
                            extraction_status="extracted",
                        )
                    )

        if not segments:
            warnings.append("DOCX document contains no extractable paragraphs or tables.")
            return ExtractionOutput(segments=[], warnings=warnings, extraction_status="empty")

        return ExtractionOutput(segments=segments, warnings=warnings, extraction_status="extracted")

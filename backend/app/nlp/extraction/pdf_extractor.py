"""PDF text extractor using PyMuPDF with page provenance and OCR-need detection."""

import pymupdf

from app.nlp.extraction.base import BaseExtractor, ExtractionOutput
from app.nlp.ingestion.document_loader import IngestedDocument
from app.schemas.nlp.document import ExtractedSegment


class PdfExtractor(BaseExtractor):
    """Extract text page by page from PDF files, flagging image-only pages."""

    method_name = "pymupdf"

    def extract(self, doc: IngestedDocument) -> ExtractionOutput:
        segments: list[ExtractedSegment] = []
        ocr_required_pages: list[int] = []
        warnings: list[str] = []

        try:
            with pymupdf.open(stream=doc.content, filetype="pdf") as pdf:
                page_count = pdf.page_count
                if page_count == 0:
                    return ExtractionOutput(
                        segments=[],
                        page_count=0,
                        warnings=["PDF document contains 0 pages."],
                        extraction_status="empty",
                    )

                for idx in range(page_count):
                    page_num = idx + 1
                    page = pdf.load_page(idx)
                    raw_text = page.get_text("text") or ""
                    has_text = bool(raw_text.strip())
                    images = page.get_images(full=False)

                    if has_text:
                        segments.append(
                            ExtractedSegment(
                                document_id=doc.document_id,
                                segment_index=len(segments),
                                text=raw_text,
                                page=page_num,
                                extraction_method=self.method_name,
                                source_location=f"page:{page_num}",
                                extraction_status="extracted",
                            )
                        )
                    elif images:
                        ocr_required_pages.append(page_num)
                        warning_msg = (
                            f"Page {page_num} appears to be image-only ({len(images)} image(s)) "
                            "and requires OCR; OCR is not enabled in Sprint 3A."
                        )
                        warnings.append(warning_msg)
                        segments.append(
                            ExtractedSegment(
                                document_id=doc.document_id,
                                segment_index=len(segments),
                                text="",
                                page=page_num,
                                extraction_method=self.method_name,
                                source_location=f"page:{page_num}",
                                extraction_status="requires_ocr",
                                warning=warning_msg,
                            )
                        )
                    else:
                        warning_msg = f"Page {page_num} is empty (no extractable text or images)."
                        warnings.append(warning_msg)
                        segments.append(
                            ExtractedSegment(
                                document_id=doc.document_id,
                                segment_index=len(segments),
                                text="",
                                page=page_num,
                                extraction_method=self.method_name,
                                source_location=f"page:{page_num}",
                                extraction_status="empty",
                                warning=warning_msg,
                            )
                        )
        except Exception as exc:
            return ExtractionOutput(
                segments=[],
                page_count=0,
                warnings=[f"PDF extraction failed: {exc}"],
                extraction_status="failed",
            )

        extracted_count = sum(1 for s in segments if s.extraction_status == "extracted")
        if extracted_count == 0 and ocr_required_pages:
            status = "requires_ocr"
        elif extracted_count == 0:
            status = "empty"
        elif ocr_required_pages or extracted_count < len(segments):
            status = "partial"
        else:
            status = "extracted"

        return ExtractionOutput(
            segments=segments,
            page_count=page_count,
            ocr_required_pages=ocr_required_pages,
            warnings=warnings,
            extraction_status=status,
        )

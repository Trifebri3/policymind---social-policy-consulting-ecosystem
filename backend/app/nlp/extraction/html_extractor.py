"""HTML text extractor using BeautifulSoup with boilerplate noise removal."""

from bs4 import BeautifulSoup

from app.nlp.extraction.base import BaseExtractor, ExtractionOutput
from app.nlp.ingestion.document_loader import IngestedDocument
from app.schemas.nlp.document import ExtractedSegment

NOISE_TAGS = ("script", "style", "noscript", "svg", "iframe", "nav", "footer", "aside")
BLOCK_TAGS = ("h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "blockquote", "pre", "td", "th")


class HtmlExtractor(BaseExtractor):
    """Extract meaningful text from HTML while removing scripts, styles, and navigation noise."""

    method_name = "beautifulsoup4"

    def extract(self, doc: IngestedDocument) -> ExtractionOutput:
        warnings: list[str] = []
        segments: list[ExtractedSegment] = []

        html_text = doc.content.decode("utf-8-sig", errors="replace")
        soup = BeautifulSoup(html_text, "html.parser")

        for tag_name in NOISE_TAGS:
            for tag in soup.find_all(tag_name):
                tag.decompose()

        current_section = "body"
        seen_texts: set[str] = set()
        block_count = 0

        for element in soup.find_all(BLOCK_TAGS):
            # Skip nested blocks whose parent is also a block we already process, unless heading
            text = " ".join(element.get_text(" ", strip=True).split())
            if not text or text in seen_texts:
                continue
            seen_texts.add(text)
            block_count += 1

            if element.name in {"h1", "h2", "h3", "h4", "h5", "h6"}:
                current_section = text[:120]

            segments.append(
                ExtractedSegment(
                    document_id=doc.document_id,
                    segment_index=len(segments),
                    text=text,
                    section=current_section,
                    extraction_method=self.method_name,
                    source_location=f"section:{current_section}/element:{element.name}#{block_count}",
                    extraction_status="extracted",
                )
            )

        if not segments:
            fallback = " ".join(soup.get_text(" ", strip=True).split())
            if fallback:
                segments.append(
                    ExtractedSegment(
                        document_id=doc.document_id,
                        segment_index=0,
                        text=fallback,
                        section="body",
                        extraction_method=self.method_name,
                        source_location="section:body",
                        extraction_status="extracted",
                    )
                )
            else:
                warnings.append("HTML document contains no meaningful text after noise removal.")
                return ExtractionOutput(segments=[], warnings=warnings, extraction_status="empty")

        return ExtractionOutput(segments=segments, warnings=warnings, extraction_status="extracted")

"""Unit tests for independent format-specific text extractors."""

from app.nlp.extraction import get_extractor
from app.nlp.ingestion import ingest_bytes, ingest_plain_text
from tests.nlp.fixtures import (
    make_csv_bytes,
    make_docx_bytes,
    make_html_bytes,
    make_image_only_pdf_bytes,
    make_json_bytes,
    make_pdf_bytes,
    make_xlsx_bytes,
)


def test_pdf_extraction_preserves_pages():
    pdf_bytes = make_pdf_bytes([
        "Page one: Ketahanan pangan daerah.",
        "Page two: Rehabilitasi lahan pertanian.",
    ])
    doc = ingest_bytes(pdf_bytes, filename="multi.pdf")
    result = get_extractor("pdf").extract(doc)

    assert result.extraction_status == "extracted"
    assert result.page_count == 2
    assert len(result.segments) == 2
    assert result.segments[0].page == 1
    assert result.segments[0].source_location == "page:1"
    assert result.segments[1].page == 2
    assert "Rehabilitasi lahan" in result.segments[1].text


def test_image_only_pdf_reports_requires_ocr():
    doc = ingest_bytes(make_image_only_pdf_bytes(), filename="scanned.pdf")
    result = get_extractor("pdf").extract(doc)

    assert result.extraction_status == "requires_ocr"
    assert result.ocr_required_pages == [1]
    assert result.segments[0].extraction_status == "requires_ocr"
    assert any("OCR" in w for w in result.warnings)


def test_docx_extraction_preserves_paragraph_and_table_order():
    doc = ingest_bytes(make_docx_bytes(), filename="policy.docx")
    result = get_extractor("docx").extract(doc)

    assert result.extraction_status == "extracted"
    texts = [s.text for s in result.segments]
    assert any("Ketahanan Pangan Daerah" in t for t in texts)
    # Table appears between the two body paragraphs
    table_idx = next(i for i, s in enumerate(result.segments) if "table:" in s.source_location)
    assert "Program: Rehabilitasi Lahan" in result.segments[table_idx].text
    assert "Evaluasi berkala" in result.segments[-1].text


def test_csv_and_xlsx_extraction_preserve_headers_and_sheets():
    csv_doc = ingest_bytes(make_csv_bytes(), filename="indicators.csv")
    csv_res = get_extractor("csv").extract(csv_doc)
    assert csv_res.extraction_status == "extracted"
    assert len(csv_res.segments) == 2
    assert csv_res.segments[0].row == 1
    assert "indicator: Poverty Rate" in csv_res.segments[0].text

    xlsx_doc = ingest_bytes(make_xlsx_bytes(), filename="data.xlsx")
    xlsx_res = get_extractor("xlsx").extract(xlsx_doc)
    assert xlsx_res.extraction_status == "extracted"
    sheets = {s.sheet for s in xlsx_res.segments}
    assert sheets == {"Indikator", "Program"}
    assert any("Tingkat Kemiskinan" in s.text for s in xlsx_res.segments)


def test_html_extraction_removes_noise_tags():
    doc = ingest_bytes(make_html_bytes(), filename="brief.html")
    result = get_extractor("html").extract(doc)

    combined = " ".join(s.text for s in result.segments)
    assert "Agricultural land degradation" in combined
    assert "tracking script" not in combined
    assert "font-family" not in combined
    assert "Copyright 2026 Policy Portal" not in combined


def test_json_extraction_preserves_json_paths():
    doc = ingest_bytes(make_json_bytes(), filename="policy.json")
    result = get_extractor("json").extract(doc)

    paths = {s.json_path for s in result.segments}
    assert "$.policy.title" in paths
    assert "$.targets[0].description" in paths


def test_txt_and_plain_text_extraction():
    txt_doc = ingest_bytes(b"Paragraph one.\n\nParagraph two.", filename="notes.txt")
    txt_res = get_extractor("txt").extract(txt_doc)
    assert len(txt_res.segments) == 2

    api_doc = ingest_plain_text("Direct API text input.", title="API Input")
    api_res = get_extractor("text").extract(api_doc)
    assert api_res.segments[0].source_location == "api:paragraph:1"

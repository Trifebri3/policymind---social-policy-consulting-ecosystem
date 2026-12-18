"""Synthetic, non-sensitive test fixtures for Sprint 3A Document Intelligence tests."""

import io
import json
import struct
import zlib

from docx import Document as DocxDocument
import openpyxl
import pymupdf


def make_pdf_bytes(pages: list[str]) -> bytes:
    """Create a multi-page PDF in memory with PyMuPDF."""
    doc = pymupdf.open()
    for page_text in pages:
        page = doc.new_page()
        if page_text:
            page.insert_text((72, 72), page_text, fontsize=11)
    try:
        return doc.tobytes()
    finally:
        doc.close()


def _make_1x1_png_bytes() -> bytes:
    """Build a minimal valid 1x1 RGB PNG image in memory."""
    def chunk(chunk_type: bytes, data: bytes) -> bytes:
        c = chunk_type + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    idat = zlib.compress(b"\x00\xff\x00\x00")
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def make_image_only_pdf_bytes() -> bytes:
    """Create a single-page PDF containing only an image and no text layer."""
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_image(pymupdf.Rect(72, 72, 200, 200), stream=_make_1x1_png_bytes())
    try:
        return doc.tobytes()
    finally:
        doc.close()


def make_docx_bytes() -> bytes:
    """Create a synthetic DOCX with headings, paragraphs, and a structured table."""
    doc = DocxDocument()
    doc.core_properties.title = "Rencana Aksi Pangan Daerah 2026"
    doc.core_properties.author = "Tim Riset Kebijakan"

    doc.add_heading("Ketahanan Pangan Daerah", level=1)
    doc.add_paragraph(
        "Pemerintah Kabupaten Bandung mengalokasikan anggaran sebesar Rp 12,5 miliar pada tahun 2026 "
        "untuk mendukung program ketahanan pangan petani kecil."
    )

    table = doc.add_table(rows=2, cols=3)
    table.rows[0].cells[0].text = "Program"
    table.rows[0].cells[1].text = "Wilayah"
    table.rows[0].cells[2].text = "Target"
    table.rows[1].cells[0].text = "Rehabilitasi Lahan"
    table.rows[1].cells[1].text = "Kabupaten Bandung"
    table.rows[1].cells[2].text = "500 hektar"

    doc.add_paragraph("Evaluasi berkala dilakukan setiap kuartal bersama dinas terkait.")

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def make_xlsx_bytes() -> bytes:
    """Create a synthetic multi-sheet XLSX workbook."""
    wb = openpyxl.Workbook()
    ws1 = wb.active
    ws1.title = "Indikator"
    ws1.append(["Wilayah", "Indikator", "Nilai_2025", "Satuan"])
    ws1.append(["Kabupaten Bandung", "Tingkat Kemiskinan", 6.45, "Persen"])
    ws1.append(["Kota Bogor", "Akses Air Bersih", 88.2, "Persen"])

    ws2 = wb.create_sheet(title="Program")
    ws2.append(["Kode", "Nama_Program", "Anggaran_Miliar"])
    ws2.append(["PRG-01", "Irigasi Tani", 4.5])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def make_csv_bytes() -> bytes:
    """Create a synthetic CSV dataset."""
    csv_text = (
        "region,indicator,value,year\n"
        "Bandung District,Poverty Rate,6.45,2025\n"
        "Garut District,Stunting Prevalence,19.8,2025\n"
    )
    return csv_text.encode("utf-8")


def make_html_bytes() -> bytes:
    """Create a synthetic HTML policy brief with script/style/nav noise."""
    html = """<!DOCTYPE html>
<html lang="en">
<head>
  <title>Regional Food Security Policy Brief</title>
  <style>body { font-family: sans-serif; }</style>
  <script>console.log("tracking script");</script>
</head>
<body>
  <nav><a href="/home">Home</a> | <a href="/about">About</a></nav>
  <main>
    <h1>Executive Summary</h1>
    <p>Agricultural land degradation can reduce crop productivity and increase economic vulnerability among smallholder farmers.</p>
    <p>In 2026, the Ministry of Agriculture proposed expanding irrigation rehabilitation across 12 districts.</p>
  </main>
  <footer>Copyright 2026 Policy Portal</footer>
</body>
</html>"""
    return html.encode("utf-8")


def make_json_bytes() -> bytes:
    """Create a synthetic JSON policy document."""
    payload = {
        "policy": {
            "id": "POL-2026-01",
            "title": "Climate Adaptation Strategy",
            "summary": "Strengthening coastal resilience and watershed management.",
        },
        "targets": [
            {"sdg": "SDG 13", "description": "Reduce climate-related agricultural losses by 15%."}
        ],
    }
    return json.dumps(payload).encode("utf-8")

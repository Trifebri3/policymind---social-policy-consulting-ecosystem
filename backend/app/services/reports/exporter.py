"""Executive-grade PDF (PyMuPDF) and DOCX (python-docx) report exporters for POLICYMIND.

Includes:
- Cover page with PolicyMind logo, teal institutional branding, metadata card & status banner
- Table of Contents (Daftar Isi) with accurate page numbers (PDF) & structured index (DOCX)
- Running Header & Footer with page numbering (suppressed on Cover Page)
- Word-wrapped body sections, source/provenance boxes, governance limitations & sign-off table
"""

from __future__ import annotations

import io
import textwrap
from datetime import datetime, timezone
from pathlib import Path

import pymupdf
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

from app.schemas.nlp.synthesis import DecisionReportSchema

# Brand palette (RGB 0..1 for PyMuPDF, hex/RGB for python-docx)
TEAL_DARK = (11 / 255, 59 / 255, 60 / 255)      # #0b3b3c
TEAL_PRIMARY = (15 / 255, 118 / 255, 110 / 255)  # #0f766e
TEAL_LIGHT = (240 / 255, 253 / 255, 250 / 255)   # #f0fdfa
TEAL_BORDER = (203 / 255, 226 / 255, 222 / 255)  # #cbe2de
SLATE_TEXT = (30 / 255, 41 / 255, 59 / 255)      # #1e293b
MUTED_TEXT = (91 / 255, 120 / 255, 118 / 255)    # #5b7876
AMBER_BG = (255 / 255, 251 / 255, 235 / 255)     # #fffbeb
AMBER_BORDER = (245 / 255, 158 / 255, 11 / 255)  # #f59e0b
AMBER_TEXT = (146 / 255, 64 / 255, 14 / 255)     # #92400e
WHITE = (1.0, 1.0, 1.0)

DOCX_TEAL_DARK = RGBColor(0x0B, 0x3B, 0x3C)
DOCX_TEAL_PRIMARY = RGBColor(0x0F, 0x76, 0x6E)
DOCX_MUTED = RGBColor(0x5B, 0x78, 0x76)
DOCX_TEXT = RGBColor(0x1E, 0x29, 0x3B)


def _find_logo_path() -> Path | None:
    """Locate PolicyMind logo across local dev and Linux production layouts."""
    root = Path(__file__).resolve().parents[4]
    candidates = [
        root / "logo.png",
        root / "frontend" / "public" / "logo.png",
        root / "Logo PolicyMind.png",
        Path(__file__).resolve().parents[3] / "logo.png",
    ]
    for p in candidates:
        if p.is_file():
            return p
    return None


def _format_status_label(status: str) -> str:
    mapping = {
        "pending_review": "DRAFT — PERLU TINJAUAN MANUSIA",
        "draft": "DRAFT — BELUM DISAHKAN",
        "in_review": "DALAM PENINJAUAN",
        "approved": "DISETUJUI (APPROVED)",
        "published": "DITERBITKAN (PUBLISHED)",
    }
    return mapping.get((status or "").lower(), (status or "DRAFT").upper())


def _format_completeness(val: str) -> str:
    mapping = {
        "complete": "Lengkap",
        "partial": "Parsial",
        "missing": "Perlu Dilengkapi",
        "insufficient": "Bukti Terbatas",
    }
    return mapping.get((val or "").lower(), val or "Tersedia")


def _safe_ascii_pdf(text: str) -> str:
    """Ensure clean characters for built-in PDF Helvetica font."""
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2022": "*",
        "\u2192": "->",
        "\u2190": "<-",
        "\u201c": '"',
        "\u201d": '"',
        "\u2018": "'",
        "\u2019": "'",
        "\u2264": "<=",
        "\u2265": ">=",
        "\u00a0": " ",
    }
    out = text or ""
    for k, v in replacements.items():
        out = out.replace(k, v)
    return out.encode("latin-1", "replace").decode("latin-1")


# =============================================================================
# PDF EXPORTER (PyMuPDF — Cover + TOC + Branded Header/Footer + Sign-off)
# =============================================================================


def export_report_to_pdf(report: DecisionReportSchema) -> bytes:
    """Render DecisionReportSchema to an executive multi-page PDF with Cover, Logo, TOC & Header/Footer."""
    doc = pymupdf.open()
    page_w, page_h = 595.0, 842.0  # A4 portrait
    margin_x = 50.0
    content_w = page_w - 2 * margin_x
    logo_path = _find_logo_path()
    now_str = datetime.now(timezone.utc).strftime("%d %B %Y")
    status_label = _format_status_label(report.review_status)

    # -------------------------------------------------------------------------
    # PAGE 1: COVER PAGE (SAMPUL)
    # -------------------------------------------------------------------------
    cover = doc.new_page(width=page_w, height=page_h)

    # Top decorative teal header band
    cover.draw_rect(pymupdf.Rect(0, 0, page_w, 16), color=None, fill=TEAL_DARK)
    cover.draw_rect(pymupdf.Rect(0, 16, page_w, 22), color=None, fill=TEAL_PRIMARY)
    # Left subtle vertical accent bar
    cover.draw_rect(pymupdf.Rect(0, 22, 10, page_h), color=None, fill=TEAL_LIGHT)

    # Logo + Brand wordmark
    logo_y = 75.0
    if logo_path is not None:
        try:
            cover.insert_image(pymupdf.Rect(margin_x, logo_y, margin_x + 76, logo_y + 76), filename=str(logo_path))
        except Exception:
            pass
    cover.insert_text((margin_x + 90, logo_y + 32), "POLICYMIND", fontsize=22, fontname="hebo", color=TEAL_DARK)
    cover.insert_text(
        (margin_x + 90, logo_y + 52),
        "Social Policy Consulting & Decision Intelligence Ecosystem",
        fontsize=10.5,
        fontname="helv",
        color=MUTED_TEXT,
    )
    cover.draw_line((margin_x, logo_y + 92), (page_w - margin_x, logo_y + 92), color=TEAL_BORDER, width=1.2)

    # Document category pill
    pill_rect = pymupdf.Rect(margin_x, 205, margin_x + 290, 230)
    cover.draw_rect(pill_rect, color=TEAL_PRIMARY, fill=TEAL_LIGHT, width=1.0)
    cover.insert_text(
        (margin_x + 12, 221),
        "LAPORAN ANALISIS KEBIJAKAN & STRATEGI PROGRAM",
        fontsize=9.2,
        fontname="hebo",
        color=TEAL_PRIMARY,
    )

    # Main Title (wrapped cleanly)
    title_lines = textwrap.wrap(_safe_ascii_pdf(report.title), width=36) or ["Laporan Analisis Kebijakan"]
    ty = 278.0
    for ln in title_lines[:4]:
        cover.insert_text((margin_x, ty), ln, fontsize=23, fontname="hebo", color=TEAL_DARK)
        ty += 31.0

    # Subtitle
    cover.insert_text(
        (margin_x, ty + 10),
        "Disusun melalui Alur Kerja Terpadu Berbasis Bukti, System Thinking, & Keselarasan SDGs",
        fontsize=11,
        fontname="helv",
        color=MUTED_TEXT,
    )

    # Executive Metadata Card
    card_top = max(430.0, ty + 55.0)
    card_rect = pymupdf.Rect(margin_x, card_top, page_w - margin_x, card_top + 172)
    cover.draw_rect(card_rect, color=TEAL_BORDER, fill=TEAL_LIGHT, width=1.2)
    cover.insert_text((margin_x + 18, card_top + 24), "IDENTITAS & METADATA DOKUMEN", fontsize=10, fontname="hebo", color=TEAL_PRIMARY)
    cover.draw_line((margin_x + 18, card_top + 32), (page_w - margin_x - 18, card_top + 32), color=TEAL_BORDER, width=0.8)

    meta_rows = [
        ("ID Laporan", _safe_ascii_pdf(report.report_id)),
        ("Versi Dokumen", f"v{_safe_ascii_pdf(str(report.report_version))}"),
        ("Institusi / Workspace", "PolicyMind NGO Workspace (@policymind.id)"),
        ("Tanggal Penyusunan", now_str),
        ("Status Tinjauan", status_label),
        ("Jumlah Bagian", f"{len(report.sections)} Bab Utama + Lampiran Pengesahan"),
    ]
    my = card_top + 52.0
    for k, v in meta_rows:
        cover.insert_text((margin_x + 18, my), k, fontsize=9.5, fontname="hebo", color=TEAL_DARK)
        cover.insert_text((margin_x + 165, my), f":  {v}", fontsize=9.5, fontname="helv", color=SLATE_TEXT)
        my += 19.0

    # Governance Notice Box at bottom of Cover
    gov_top = page_h - 150.0
    cover.draw_rect(pymupdf.Rect(margin_x, gov_top, page_w - margin_x, gov_top + 78), color=AMBER_BORDER, fill=AMBER_BG, width=1.0)
    cover.insert_text((margin_x + 14, gov_top + 20), "PERHATIAN TATA KELOLA (DECISION-SUPPORT NOTICE)", fontsize=9, fontname="hebo", color=AMBER_TEXT)
    gov_lines = textwrap.wrap(
        "POLICYMIND adalah sistem pendukung keputusan berbasis bukti, bukan pengambil keputusan otomatis. "
        "Seluruh temuan, hipotesis akar masalah, dan rekomendasi program dalam dokumen ini wajib ditinjau dan "
        "disahkan oleh pimpinan organisasi sebelum ditetapkan sebagai kebijakan resmi.",
        width=84,
    )
    gy = gov_top + 36.0
    for gl in gov_lines:
        cover.insert_text((margin_x + 14, gy), gl, fontsize=8.5, fontname="helv", color=AMBER_TEXT)
        gy += 12.5

    # Bottom footer band on Cover
    cover.draw_rect(pymupdf.Rect(0, page_h - 32, page_w, page_h), color=None, fill=TEAL_DARK)
    cover.insert_text(
        (margin_x, page_h - 13),
        "POLICYMIND • Evidence-Grounded Policy & Program Intelligence",
        fontsize=8.5,
        fontname="helv",
        color=WHITE,
    )

    # -------------------------------------------------------------------------
    # PAGE 2: TABLE OF CONTENTS PLACEHOLDER (filled via doc[1] after body pages)
    # -------------------------------------------------------------------------
    doc.new_page(width=page_w, height=page_h)

    # -------------------------------------------------------------------------
    # PAGE 3+: BODY SECTIONS WITH AUTOMATIC PAGINATION
    # -------------------------------------------------------------------------
    toc_entries: list[tuple[str, str, int]] = []
    cur_page = doc.new_page(width=page_w, height=page_h)
    y = 78.0

    def _new_body_page() -> None:
        nonlocal cur_page, y
        cur_page = doc.new_page(width=page_w, height=page_h)
        y = 78.0

    def _ensure_space(needed: float) -> None:
        if y + needed > page_h - 68.0:
            _new_body_page()

    def _draw_wrapped_text(
        text: str,
        *,
        x: float = margin_x,
        fontsize: float = 10.0,
        fontname: str = "helv",
        color: tuple[float, float, float] = SLATE_TEXT,
        max_chars: int = 86,
        line_h: float = 14.5,
    ) -> None:
        nonlocal y
        safe = _safe_ascii_pdf(text)
        for para in safe.split("\n"):
            para = para.strip()
            if not para:
                y += 6.0
                continue
            for ln in textwrap.wrap(para, width=max_chars):
                _ensure_space(line_h + 4)
                cur_page.insert_text((x, y), ln, fontsize=fontsize, fontname=fontname, color=color)
                y += line_h
            y += 4.0

    for sec in report.sections:
        _ensure_space(75.0)
        sec_page_num = len(doc)  # 1-based page number
        sec_num_label = f"BAB {sec.section_number}"
        sec_title_clean = _safe_ascii_pdf(sec.title)
        toc_entries.append((sec_num_label, sec_title_clean, sec_page_num))

        # Section header banner
        pill = pymupdf.Rect(margin_x, y - 13, margin_x + 48, y + 5)
        cur_page.draw_rect(pill, color=None, fill=TEAL_PRIMARY)
        cur_page.insert_text((margin_x + 8, y - 1), sec_num_label, fontsize=8.5, fontname="hebo", color=WHITE)

        cur_page.insert_text((margin_x + 56, y), sec_title_clean[:68], fontsize=13.0, fontname="hebo", color=TEAL_DARK)
        comp_txt = f"[{_format_completeness(sec.completeness)}]"
        cur_page.insert_text((page_w - margin_x - 85, y - 1), comp_txt, fontsize=8.5, fontname="helv", color=MUTED_TEXT)
        y += 8.0
        cur_page.draw_line((margin_x, y), (page_w - margin_x, y), color=TEAL_BORDER, width=1.0)
        y += 16.0

        # Section Body Content
        _draw_wrapped_text(sec.content or "Konten bagian ini belum tersedia.", fontsize=10.0, line_h=14.5)

        # Provenance / Sources Box if present
        if sec.source_references:
            src_str = ", ".join(_safe_ascii_pdf(s) for s in sec.source_references)
            src_lines = textwrap.wrap(f"Referensi & Bukti Sumber: {src_str}", width=82)
            box_h = 16.0 + len(src_lines) * 12.5
            _ensure_space(box_h + 10)
            cur_page.draw_rect(
                pymupdf.Rect(margin_x, y - 4, page_w - margin_x, y - 4 + box_h),
                color=TEAL_BORDER,
                fill=TEAL_LIGHT,
                width=0.8,
            )
            sy = y + 10.0
            for sl in src_lines:
                cur_page.insert_text((margin_x + 10, sy), sl, fontsize=8.5, fontname="helv", color=TEAL_DARK)
                sy += 12.5
            y += box_h + 10.0

        y += 10.0

    # -------------------------------------------------------------------------
    # FINAL SECTION: LEMBAR PENGESAHAN & KETERBATASAN ANALISIS
    # -------------------------------------------------------------------------
    _ensure_space(210.0)
    sign_page_num = len(doc)
    toc_entries.append(("LAMPIRAN", "Catatan Keterbatasan & Lembar Pengesahan", sign_page_num))

    cur_page.draw_rect(pymupdf.Rect(margin_x, y - 13, margin_x + 62, y + 5), color=None, fill=TEAL_DARK)
    cur_page.insert_text((margin_x + 7, y - 1), "LAMPIRAN", fontsize=8.5, fontname="hebo", color=WHITE)
    cur_page.insert_text((margin_x + 70, y), "Catatan Keterbatasan & Lembar Pengesahan", fontsize=13, fontname="hebo", color=TEAL_DARK)
    y += 8.0
    cur_page.draw_line((margin_x, y), (page_w - margin_x, y), color=TEAL_BORDER, width=1.0)
    y += 16.0

    _draw_wrapped_text(
        "1. Keterbatasan Bukti: Sebagian hasil ekstraksi NLP dan pemetaan sistem masih berstatus kandidat yang memerlukan validasi pakar lapangan.\n"
        "2. Sifat Rekomendasi: Angka perkiraan anggaran dan proyeksi dampak merupakan simulasi awal untuk membantu diskusi pengambilan keputusan.",
        fontsize=9.5,
        color=MUTED_TEXT,
    )
    y += 10.0

    # Sign-off table
    _ensure_space(115.0)
    col_w = content_w / 3.0
    headers = ["Disusun Oleh (Analis)", "Ditinjau Oleh (Manajer Program)", "Disetujui Oleh (Pimpinan)"]
    cur_page.draw_rect(pymupdf.Rect(margin_x, y, page_w - margin_x, y + 22), color=TEAL_BORDER, fill=TEAL_LIGHT, width=0.8)
    cur_page.draw_rect(pymupdf.Rect(margin_x, y + 22, page_w - margin_x, y + 92), color=TEAL_BORDER, fill=WHITE, width=0.8)
    for i, h in enumerate(headers):
        cx = margin_x + i * col_w
        if i > 0:
            cur_page.draw_line((cx, y), (cx, y + 92), color=TEAL_BORDER, width=0.8)
        cur_page.insert_text((cx + 8, y + 14), h, fontsize=8.5, fontname="hebo", color=TEAL_DARK)
        cur_page.insert_text((cx + 8, y + 74), "Nama: ___________________", fontsize=8.5, fontname="helv", color=MUTED_TEXT)
        cur_page.insert_text((cx + 8, y + 86), "Tanggal: _________________", fontsize=8.5, fontname="helv", color=MUTED_TEXT)

    # -------------------------------------------------------------------------
    # FILL PAGE 2: TABLE OF CONTENTS (DAFTAR ISI) WITH EXACT PAGE NUMBERS
    # -------------------------------------------------------------------------
    toc_page = doc[1]
    toc_page.insert_text((margin_x, 90), "DAFTAR ISI", fontsize=18, fontname="hebo", color=TEAL_DARK)
    toc_page.insert_text(
        (margin_x, 108),
        "Navigasi Bab dan Lampiran Laporan Analisis Kebijakan",
        fontsize=9.5,
        fontname="helv",
        color=MUTED_TEXT,
    )
    toc_page.draw_line((margin_x, 118), (page_w - margin_x, 118), color=TEAL_PRIMARY, width=1.8)

    ty = 148.0
    for code, title, pg_num in toc_entries:
        if ty > page_h - 140:
            break
        toc_page.insert_text((margin_x, ty), code, fontsize=9.5, fontname="hebo", color=TEAL_PRIMARY)
        label = title[:58]
        toc_page.insert_text((margin_x + 68, ty), label, fontsize=10.0, fontname="helv", color=SLATE_TEXT)
        toc_page.insert_text((page_w - margin_x - 36, ty), f"Hal. {pg_num}", fontsize=9.5, fontname="hebo", color=TEAL_DARK)
        toc_page.draw_line((margin_x, ty + 6), (page_w - margin_x, ty + 6), color=TEAL_BORDER, width=0.5)
        ty += 24.0

    # Keterangan Panduan Membaca di bawah Daftar Isi
    guide_y = max(ty + 24.0, page_h - 170.0)
    if guide_y < page_h - 90:
        toc_page.draw_rect(pymupdf.Rect(margin_x, guide_y, page_w - margin_x, guide_y + 72), color=TEAL_BORDER, fill=TEAL_LIGHT, width=0.8)
        toc_page.insert_text((margin_x + 12, guide_y + 18), "KETERANGAN STATUS KELENGKAPAN BAGIAN", fontsize=9, fontname="hebo", color=TEAL_DARK)
        toc_page.insert_text((margin_x + 12, guide_y + 34), "* [Lengkap]  : Didukung data & hasil analisis terstruktur dari alur kerja POLICYMIND.", fontsize=8.5, fontname="helv", color=SLATE_TEXT)
        toc_page.insert_text((margin_x + 12, guide_y + 48), "* [Parsial]  : Sebagian bukti tersedia; disarankan verifikasi tambahan oleh tim lapangan.", fontsize=8.5, fontname="helv", color=SLATE_TEXT)
        toc_page.insert_text((margin_x + 12, guide_y + 62), "* Status Dokumen: " + status_label, fontsize=8.5, fontname="hebo", color=TEAL_PRIMARY)

    # -------------------------------------------------------------------------
    # APPLY RUNNING HEADER & FOOTER TO ALL PAGES EXCEPT COVER (PAGE 1)
    # -------------------------------------------------------------------------
    total_pages = len(doc)
    for idx in range(1, total_pages):
        p = doc[idx]
        # Header
        if logo_path is not None:
            try:
                p.insert_image(pymupdf.Rect(margin_x, 22, margin_x + 20, 42), filename=str(logo_path))
            except Exception:
                pass
        p.insert_text((margin_x + 26, 35), "POLICYMIND  |  Laporan Analisis Kebijakan", fontsize=8.5, fontname="hebo", color=TEAL_DARK)
        p.insert_text((page_w - margin_x - 130, 35), f"ID: {_safe_ascii_pdf(report.report_id)}", fontsize=8.5, fontname="helv", color=MUTED_TEXT)
        p.draw_line((margin_x, 48), (page_w - margin_x, 48), color=TEAL_BORDER, width=0.8)

        # Footer
        p.draw_line((margin_x, page_h - 46), (page_w - margin_x, page_h - 46), color=TEAL_BORDER, width=0.8)
        p.insert_text(
            (margin_x, page_h - 32),
            f"PolicyMind NGO Workspace  |  v{report.report_version}  |  {now_str}",
            fontsize=8.0,
            fontname="helv",
            color=MUTED_TEXT,
        )
        p.insert_text(
            (page_w - margin_x - 82, page_h - 32),
            f"Halaman {idx + 1} dari {total_pages}",
            fontsize=8.0,
            fontname="hebo",
            color=TEAL_DARK,
        )

    data = doc.tobytes()
    doc.close()
    return data


# =============================================================================
# DOCX EXPORTER (python-docx — Cover + Logo + Daftar Isi + Header/Footer)
# =============================================================================


def _set_cell_shading(cell, fill_hex: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def _add_bottom_border(paragraph, color_hex: str = "0F766E") -> None:
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "12")
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), color_hex)
    pBdr.append(bottom)
    pPr.append(pBdr)


def export_report_to_docx(report: DecisionReportSchema) -> bytes:
    """Render DecisionReportSchema to an executive DOCX document with Cover, Logo, TOC & Sign-off."""
    doc = Document()
    logo_path = _find_logo_path()
    now_str = datetime.now(timezone.utc).strftime("%d %B %Y")
    status_label = _format_status_label(report.review_status)

    # Page margins & default typography
    section = doc.sections[0]
    section.top_margin = Inches(0.9)
    section.bottom_margin = Inches(0.85)
    section.left_margin = Inches(0.9)
    section.right_margin = Inches(0.9)
    section.different_first_page_header_footer = True

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = DOCX_TEXT

    # Running Header & Footer (Pages 2+)
    hdr = section.header.paragraphs[0]
    hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    rh = hdr.add_run(f"POLICYMIND  |  Laporan Analisis Kebijakan  |  ID: {report.report_id}")
    rh.font.size = Pt(8.5)
    rh.font.color.rgb = DOCX_MUTED

    ftr = section.footer.paragraphs[0]
    ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rf = ftr.add_run(f"PolicyMind NGO Workspace (@policymind.id)  •  Versi {report.report_version}  •  {status_label}")
    rf.font.size = Pt(8.5)
    rf.font.color.rgb = DOCX_MUTED

    # -------------------------------------------------------------------------
    # PAGE 1: COVER PAGE (SAMPUL)
    # -------------------------------------------------------------------------
    if logo_path is not None:
        p_logo = doc.add_paragraph()
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_logo.paragraph_format.space_before = Pt(24)
        p_logo.add_run().add_picture(str(logo_path), width=Inches(1.25))

    p_brand = doc.add_paragraph()
    p_brand.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_brand = p_brand.add_run("POLICYMIND")
    r_brand.bold = True
    r_brand.font.size = Pt(22)
    r_brand.font.color.rgb = DOCX_TEAL_DARK

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(24)
    r_sub = p_sub.add_run("LAPORAN ANALISIS KEBIJAKAN & STRATEGI PROGRAM")
    r_sub.bold = True
    r_sub.font.size = Pt(10.5)
    r_sub.font.color.rgb = DOCX_TEAL_PRIMARY

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(12)
    p_title.paragraph_format.space_after = Pt(18)
    r_title = p_title.add_run(report.title)
    r_title.bold = True
    r_title.font.size = Pt(20)
    r_title.font.color.rgb = DOCX_TEAL_DARK

    # Metadata Table on Cover
    meta_tbl = doc.add_table(rows=6, cols=2)
    meta_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta_tbl.style = "Table Grid"
    meta_rows = [
        ("ID Laporan", report.report_id),
        ("Versi Dokumen", f"v{report.report_version}"),
        ("Institusi / Workspace", "PolicyMind NGO Workspace (@policymind.id)"),
        ("Tanggal Penyusunan", now_str),
        ("Status Tinjauan", status_label),
        ("Cakupan Isi", f"{len(report.sections)} Bab Utama + Lampiran Pengesahan"),
    ]
    for idx, (k, v) in enumerate(meta_rows):
        c0, c1 = meta_tbl.rows[idx].cells[0], meta_tbl.rows[idx].cells[1]
        _set_cell_shading(c0, "F0FDFA")
        c0.text = k
        c1.text = str(v)
        for r in c0.paragraphs[0].runs:
            r.bold = True
            r.font.size = Pt(9.5)
            r.font.color.rgb = DOCX_TEAL_DARK
        for r in c1.paragraphs[0].runs:
            r.font.size = Pt(9.5)

    p_gov = doc.add_paragraph()
    p_gov.paragraph_format.space_before = Pt(24)
    rg1 = p_gov.add_run("Catatan Tata Kelola: ")
    rg1.bold = True
    rg1.font.size = Pt(9)
    rg1.font.color.rgb = RGBColor(0x92, 0x40, 0x0E)
    rg2 = p_gov.add_run(
        "POLICYMIND adalah sistem pendukung keputusan berbasis bukti. Seluruh temuan dan rekomendasi "
        "wajib ditinjau serta disahkan oleh pimpinan organisasi sebelum ditetapkan sebagai keputusan resmi."
    )
    rg2.font.size = Pt(9)
    rg2.font.color.rgb = RGBColor(0x92, 0x40, 0x0E)

    doc.add_page_break()

    # -------------------------------------------------------------------------
    # PAGE 2: DAFTAR ISI (TABLE OF CONTENTS)
    # -------------------------------------------------------------------------
    p_toc = doc.add_paragraph()
    rtoc = p_toc.add_run("DAFTAR ISI")
    rtoc.bold = True
    rtoc.font.size = Pt(16)
    rtoc.font.color.rgb = DOCX_TEAL_DARK
    _add_bottom_border(p_toc, "0F766E")

    toc_tbl = doc.add_table(rows=1 + len(report.sections) + 1, cols=3)
    toc_tbl.style = "Table Grid"
    for i, h in enumerate(["Bab", "Judul Bagian", "Status Kelengkapan"]):
        cell = toc_tbl.rows[0].cells[i]
        _set_cell_shading(cell, "0B3B3C")
        cell.text = h
        for r in cell.paragraphs[0].runs:
            r.bold = True
            r.font.size = Pt(9.5)
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for idx, sec in enumerate(report.sections, start=1):
        row = toc_tbl.rows[idx]
        row.cells[0].text = f"BAB {sec.section_number}"
        row.cells[1].text = sec.title
        row.cells[2].text = _format_completeness(sec.completeness)
        for c in row.cells:
            for r in c.paragraphs[0].runs:
                r.font.size = Pt(9.5)

    last_row = toc_tbl.rows[-1]
    last_row.cells[0].text = "LAMPIRAN"
    last_row.cells[1].text = "Catatan Keterbatasan & Lembar Pengesahan"
    last_row.cells[2].text = "Wajib Diisi"
    for c in last_row.cells:
        for r in c.paragraphs[0].runs:
            r.font.size = Pt(9.5)

    doc.add_page_break()

    # -------------------------------------------------------------------------
    # PAGE 3+: BODY SECTIONS
    # -------------------------------------------------------------------------
    for sec in report.sections:
        p_h = doc.add_paragraph()
        p_h.paragraph_format.space_before = Pt(14)
        p_h.paragraph_format.space_after = Pt(6)
        r_num = p_h.add_run(f"BAB {sec.section_number}. ")
        r_num.bold = True
        r_num.font.size = Pt(13)
        r_num.font.color.rgb = DOCX_TEAL_PRIMARY
        r_t = p_h.add_run(f"{sec.title}  [{_format_completeness(sec.completeness)}]")
        r_t.bold = True
        r_t.font.size = Pt(13)
        r_t.font.color.rgb = DOCX_TEAL_DARK
        _add_bottom_border(p_h, "CBE2DE")

        p_body = doc.add_paragraph(sec.content or "Konten bagian ini belum tersedia.")
        p_body.paragraph_format.line_spacing = 1.15
        p_body.paragraph_format.space_after = Pt(8)

        if sec.source_references:
            p_src = doc.add_paragraph()
            rs1 = p_src.add_run("Referensi & Bukti Sumber: ")
            rs1.bold = True
            rs1.font.size = Pt(9)
            rs1.font.color.rgb = DOCX_TEAL_PRIMARY
            rs2 = p_src.add_run(", ".join(sec.source_references))
            rs2.italic = True
            rs2.font.size = Pt(9)
            rs2.font.color.rgb = DOCX_MUTED

    # -------------------------------------------------------------------------
    # FINAL SECTION: LEMBAR PENGESAHAN
    # -------------------------------------------------------------------------
    p_sign = doc.add_paragraph()
    p_sign.paragraph_format.space_before = Pt(18)
    rsign = p_sign.add_run("LAMPIRAN — Catatan Keterbatasan & Lembar Pengesahan")
    rsign.bold = True
    rsign.font.size = Pt(13)
    rsign.font.color.rgb = DOCX_TEAL_DARK
    _add_bottom_border(p_sign, "0F766E")

    doc.add_paragraph(
        "1. Keterbatasan Bukti: Sebagian hasil ekstraksi NLP dan pemetaan sistem masih berstatus kandidat yang memerlukan validasi pakar lapangan.\n"
        "2. Sifat Rekomendasi: Perkiraan anggaran dan proyeksi dampak merupakan simulasi awal untuk mendukung diskusi pengambilan keputusan."
    )

    sign_tbl = doc.add_table(rows=2, cols=3)
    sign_tbl.style = "Table Grid"
    for i, h in enumerate(["Disusun Oleh (Analis)", "Ditinjau Oleh (Manajer Program)", "Disetujui Oleh (Pimpinan)"]):
        c = sign_tbl.rows[0].cells[i]
        _set_cell_shading(c, "F0FDFA")
        c.text = h
        for r in c.paragraphs[0].runs:
            r.bold = True
            r.font.size = Pt(9)
            r.font.color.rgb = DOCX_TEAL_DARK
        sign_tbl.rows[1].cells[i].text = "\n\n\nNama: _________________\nTanggal: _______________"

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()

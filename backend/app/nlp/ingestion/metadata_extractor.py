"""Metadata extraction for supported document formats."""

import io
import json
from typing import Any

from bs4 import BeautifulSoup
from docx import Document as DocxDocument
import openpyxl
import pymupdf

from app.nlp.ingestion.document_loader import IngestedDocument


def _clean_meta_dict(raw: dict[str, Any]) -> dict[str, Any]:
    """Remove empty values and ensure JSON-serializable metadata."""
    cleaned: dict[str, Any] = {}
    for key, value in raw.items():
        if value is None:
            continue
        text_val = str(value).strip() if not isinstance(value, (int, float, bool, list, dict)) else value
        if text_val != "" and text_val != [] and text_val != {}:
            cleaned[key] = text_val
    return cleaned


def extract_document_metadata(doc: IngestedDocument) -> dict[str, Any]:
    """Extract format-specific metadata without exposing internal file paths."""
    base_meta: dict[str, Any] = {
        "file_type": doc.file_type,
        "mime_type": doc.mime_type,
        "file_size_bytes": doc.file_size_bytes,
        "sha256": doc.sha256,
        "original_filename": doc.original_filename,
        "ingested_at": doc.ingested_at.isoformat(),
    }

    try:
        if doc.file_type == "pdf":
            with pymupdf.open(stream=doc.content, filetype="pdf") as pdf:
                pdf_meta = pdf.metadata or {}
                base_meta.update(
                    _clean_meta_dict(
                        {
                            "title": pdf_meta.get("title"),
                            "author": pdf_meta.get("author"),
                            "subject": pdf_meta.get("subject"),
                            "creator": pdf_meta.get("creator"),
                            "producer": pdf_meta.get("producer"),
                            "creation_date": pdf_meta.get("creationDate"),
                            "page_count": pdf.page_count,
                        }
                    )
                )
        elif doc.file_type == "docx":
            docx_doc = DocxDocument(io.BytesIO(doc.content))
            props = docx_doc.core_properties
            base_meta.update(
                _clean_meta_dict(
                    {
                        "title": props.title,
                        "author": props.author,
                        "subject": props.subject,
                        "created": props.created.isoformat() if props.created else None,
                        "modified": props.modified.isoformat() if props.modified else None,
                        "paragraph_count": len(docx_doc.paragraphs),
                        "table_count": len(docx_doc.tables),
                    }
                )
            )
        elif doc.file_type == "xlsx":
            wb = openpyxl.load_workbook(io.BytesIO(doc.content), read_only=True, data_only=True)
            try:
                base_meta.update(
                    {
                        "sheet_names": list(wb.sheetnames),
                        "sheet_count": len(wb.sheetnames),
                    }
                )
            finally:
                wb.close()
        elif doc.file_type == "html":
            soup = BeautifulSoup(doc.content.decode("utf-8", errors="replace"), "html.parser")
            title_tag = soup.find("title")
            html_tag = soup.find("html")
            desc_tag = soup.find("meta", attrs={"name": "description"})
            base_meta.update(
                _clean_meta_dict(
                    {
                        "title": title_tag.get_text(strip=True) if title_tag else None,
                        "declared_html_lang": html_tag.get("lang") if html_tag else None,
                        "description": desc_tag.get("content") if desc_tag else None,
                    }
                )
            )
        elif doc.file_type == "json":
            parsed = json.loads(doc.content.decode("utf-8-sig", errors="replace"))
            if isinstance(parsed, dict):
                base_meta["json_root_type"] = "object"
                base_meta["json_top_keys"] = list(parsed.keys())[:25]
            elif isinstance(parsed, list):
                base_meta["json_root_type"] = "array"
                base_meta["json_array_length"] = len(parsed)
    except Exception:
        # Metadata extraction is best-effort; extraction stage handles content errors explicitly.
        pass

    return base_meta

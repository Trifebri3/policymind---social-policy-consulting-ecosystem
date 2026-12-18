"""Tabular text extractor for CSV and XLSX files preserving sheets, rows, and headers."""

import io
from typing import Any

import pandas as pd

from app.nlp.extraction.base import BaseExtractor, ExtractionOutput
from app.nlp.ingestion.document_loader import IngestedDocument
from app.schemas.nlp.document import ExtractedSegment


def _format_row(headers: list[str], values: list[Any], sheet: str, row_num: int) -> str:
    """Format a tabular row while preserving column headers."""
    parts: list[str] = []
    for col_name, val in zip(headers, values):
        if pd.isna(val):
            continue
        val_str = str(val).strip()
        if val_str:
            parts.append(f"{col_name}: {val_str}")
    if not parts:
        return ""
    return f"[{sheet} | Row {row_num}] " + "; ".join(parts)


class TabularExtractor(BaseExtractor):
    """Extract CSV and XLSX data while preserving sheet, row, and header context."""

    method_name = "pandas-openpyxl"

    def extract(self, doc: IngestedDocument) -> ExtractionOutput:
        segments: list[ExtractedSegment] = []
        warnings: list[str] = []

        try:
            if doc.file_type == "csv":
                df = pd.read_csv(io.BytesIO(doc.content))
                sheets: dict[str, pd.DataFrame] = {"csv": df}
                method = "pandas"
            elif doc.file_type == "xlsx":
                sheets = pd.read_excel(io.BytesIO(doc.content), sheet_name=None, engine="openpyxl")
                method = "pandas-openpyxl"
            else:
                return ExtractionOutput(
                    segments=[],
                    warnings=[f"Unsupported tabular type: {doc.file_type}"],
                    extraction_status="failed",
                )
        except Exception as exc:
            return ExtractionOutput(
                segments=[],
                warnings=[f"Tabular extraction failed: {exc}"],
                extraction_status="failed",
            )

        for sheet_name, df in sheets.items():
            if df.empty:
                warnings.append(f"Sheet '{sheet_name}' is empty.")
                continue

            headers = [str(col).strip() for col in df.columns]
            for idx, row in df.iterrows():
                row_num = int(idx) + 1 if isinstance(idx, (int, float)) else len(segments) + 1
                formatted = _format_row(headers, list(row.values), sheet_name, row_num)
                if not formatted:
                    continue
                segments.append(
                    ExtractedSegment(
                        document_id=doc.document_id,
                        segment_index=len(segments),
                        text=formatted,
                        section=sheet_name,
                        sheet=sheet_name,
                        row=row_num,
                        extraction_method=method,
                        source_location=f"sheet:{sheet_name}/row:{row_num}",
                        extraction_status="extracted",
                    )
                )

        if not segments:
            warnings.append("Tabular document contains no non-empty data rows.")
            return ExtractionOutput(segments=[], warnings=warnings, extraction_status="empty")

        return ExtractionOutput(segments=segments, warnings=warnings, extraction_status="extracted")

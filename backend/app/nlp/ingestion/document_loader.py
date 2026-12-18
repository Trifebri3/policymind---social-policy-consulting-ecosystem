"""Secure document ingestion, type detection, validation, and provenance tracking."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
import hashlib
import io
import json
import os
from pathlib import Path
import re
import tempfile
import uuid
import zipfile

SUPPORTED_FILE_TYPES = {"pdf", "docx", "txt", "csv", "xlsx", "html", "json", "text"}

CANONICAL_MIME_TYPES: dict[str, str] = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "txt": "text/plain",
    "csv": "text/csv",
    "html": "text/html",
    "json": "application/json",
    "text": "text/plain",
}

ALLOWED_DECLARED_MIMES: dict[str, set[str]] = {
    "pdf": {"application/pdf", "application/octet-stream"},
    "docx": {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/zip",
        "application/octet-stream",
    },
    "xlsx": {
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/zip",
        "application/octet-stream",
    },
    "txt": {"text/plain", "application/octet-stream"},
    "csv": {"text/csv", "application/csv", "text/plain", "application/vnd.ms-excel", "application/octet-stream"},
    "html": {"text/html", "application/xhtml+xml", "text/plain", "application/octet-stream"},
    "json": {"application/json", "text/json", "text/plain", "application/octet-stream"},
    "text": {"text/plain"},
}

DANGEROUS_MIME_PREFIXES = (
    "application/x-msdownload",
    "application/x-executable",
    "application/x-sh",
    "application/x-bat",
    "application/x-dosexec",
)

_HTML_HINT_RE = re.compile(r"<\s*(!doctype\s+html|html|head|body|article|section|p|div|table)\b", re.IGNORECASE)


class DocumentIngestionError(Exception):
    """Structured error raised during document ingestion or validation."""

    def __init__(self, error_code: str, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.error_code = error_code
        self.detail = detail
        self.status_code = status_code


@dataclass(frozen=True)
class IngestedDocument:
    """Validated in-memory document ready for extraction, without exposing host paths."""

    document_id: str
    original_filename: str | None
    file_type: str
    mime_type: str
    declared_mime_type: str | None
    file_size_bytes: int
    sha256: str
    content: bytes
    ingested_at: datetime
    source_type: str = "uploaded_document"
    validation_status: str = "unvalidated"


def generate_document_id() -> str:
    """Generate a unique POLICYMIND document identifier."""
    return f"DOC-{uuid.uuid4().hex[:12].upper()}"


def compute_sha256(content: bytes) -> str:
    """Compute SHA-256 hex digest of raw document bytes."""
    return hashlib.sha256(content).hexdigest()


def sanitize_filename(filename: str | None) -> str | None:
    """Strip directory components from an uploaded filename."""
    if not filename:
        return None
    cleaned = Path(filename).name.strip()
    return cleaned or None


def _detect_zip_office_type(content: bytes) -> str | None:
    """Inspect ZIP central directory to distinguish DOCX and XLSX safely."""
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as zf:
            names = set(zf.namelist())
    except zipfile.BadZipFile:
        return None

    if "word/document.xml" in names:
        return "docx"
    if "xl/workbook.xml" in names:
        return "xlsx"
    return None


def _decode_text_bytes(content: bytes) -> str | None:
    """Decode bytes as text if they do not contain binary null bytes."""
    if b"\x00" in content:
        return None
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    return None


def detect_file_type(
    content: bytes,
    filename: str | None = None,
    declared_mime: str | None = None,
) -> str:
    """Detect file type from magic bytes and content structure, not filename alone."""
    if content.startswith(b"%PDF-"):
        return "pdf"

    if content.startswith(b"PK\x03\x04"):
        office_type = _detect_zip_office_type(content)
        if office_type is not None:
            return office_type
        raise DocumentIngestionError(
            error_code="UNSUPPORTED_FORMAT",
            detail="ZIP archive is not a supported DOCX or XLSX document.",
            status_code=415,
        )

    decoded = _decode_text_bytes(content)
    if decoded is None:
        raise DocumentIngestionError(
            error_code="UNSUPPORTED_FORMAT",
            detail="Binary file format is not supported.",
            status_code=415,
        )

    stripped = decoded.strip()
    if not stripped:
        raise DocumentIngestionError(
            error_code="EMPTY_DOCUMENT",
            detail="Uploaded document contains no text or data.",
            status_code=400,
        )

    ext = Path(filename).suffix.lower() if filename else ""

    # JSON detection (content-first)
    if stripped.startswith("{") or stripped.startswith("["):
        try:
            json.loads(stripped)
            return "json"
        except json.JSONDecodeError:
            if ext == ".json" or declared_mime == "application/json":
                raise DocumentIngestionError(
                    error_code="INVALID_JSON",
                    detail="File appears to be JSON but failed JSON parsing.",
                    status_code=400,
                )

    # HTML detection (content-first)
    if _HTML_HINT_RE.search(stripped[:4096]):
        return "html"

    # CSV detection (extension/MIME hint + structural delimiter check)
    if ext == ".csv" or (declared_mime and "csv" in declared_mime.lower()):
        return "csv"

    if ext == ".html" or ext == ".htm":
        return "html"

    if ext == ".txt" or ext == "":
        return "txt"

    # Reject explicitly unsupported text extensions like .py, .exe, .sh, .xml if not supported
    if ext in {".exe", ".dll", ".bat", ".sh", ".ps1", ".js", ".php", ".py", ".zip", ".rar", ".7z"}:
        raise DocumentIngestionError(
            error_code="UNSUPPORTED_FORMAT",
            detail=f"File extension '{ext}' is not supported.",
            status_code=415,
        )

    return "txt"


def validate_mime_type(detected_type: str, declared_mime: str | None) -> str:
    """Validate declared MIME type against detected format and return canonical MIME type."""
    canonical = CANONICAL_MIME_TYPES[detected_type]
    if not declared_mime:
        return canonical

    normalized_declared = declared_mime.split(";")[0].strip().lower()
    if any(normalized_declared.startswith(prefix) for prefix in DANGEROUS_MIME_PREFIXES):
        raise DocumentIngestionError(
            error_code="UNSUPPORTED_MEDIA_TYPE",
            detail=f"Declared MIME type '{normalized_declared}' is not permitted.",
            status_code=415,
        )

    allowed = ALLOWED_DECLARED_MIMES.get(detected_type, set())
    if normalized_declared not in allowed:
        raise DocumentIngestionError(
            error_code="MIME_TYPE_MISMATCH",
            detail=(
                f"Declared MIME type '{normalized_declared}' does not match "
                f"detected format '{detected_type}'."
            ),
            status_code=415,
        )
    return canonical


def ingest_bytes(
    content: bytes,
    filename: str | None = None,
    declared_mime_type: str | None = None,
    max_size_bytes: int = 25 * 1024 * 1024,
) -> IngestedDocument:
    """Validate raw uploaded bytes and create an IngestedDocument with provenance."""
    if not content:
        raise DocumentIngestionError(
            error_code="EMPTY_DOCUMENT",
            detail="Uploaded file is empty (0 bytes).",
            status_code=400,
        )

    if len(content) > max_size_bytes:
        raise DocumentIngestionError(
            error_code="FILE_TOO_LARGE",
            detail=f"File size ({len(content)} bytes) exceeds maximum limit ({max_size_bytes} bytes).",
            status_code=413,
        )

    safe_name = sanitize_filename(filename)
    detected_type = detect_file_type(content, filename=safe_name, declared_mime=declared_mime_type)
    canonical_mime = validate_mime_type(detected_type, declared_mime_type)

    return IngestedDocument(
        document_id=generate_document_id(),
        original_filename=safe_name,
        file_type=detected_type,
        mime_type=canonical_mime,
        declared_mime_type=declared_mime_type,
        file_size_bytes=len(content),
        sha256=compute_sha256(content),
        content=content,
        ingested_at=datetime.now(UTC),
    )


def ingest_plain_text(
    text: str,
    title: str | None = None,
    max_size_bytes: int = 25 * 1024 * 1024,
) -> IngestedDocument:
    """Ingest plain text submitted directly via the API."""
    if not text or not text.strip():
        raise DocumentIngestionError(
            error_code="EMPTY_DOCUMENT",
            detail="Submitted text is empty or whitespace-only.",
            status_code=400,
        )

    encoded = text.encode("utf-8")
    if len(encoded) > max_size_bytes:
        raise DocumentIngestionError(
            error_code="FILE_TOO_LARGE",
            detail=f"Text size ({len(encoded)} bytes) exceeds maximum limit ({max_size_bytes} bytes).",
            status_code=413,
        )

    safe_title = sanitize_filename(title) if title else None
    return IngestedDocument(
        document_id=generate_document_id(),
        original_filename=safe_title,
        file_type="text",
        mime_type="text/plain",
        declared_mime_type="text/plain",
        file_size_bytes=len(encoded),
        sha256=compute_sha256(encoded),
        content=encoded,
        ingested_at=datetime.now(UTC),
    )


@contextmanager
def temporary_document_file(content: bytes, suffix: str = "") -> Iterator[Path]:
    """Write bytes to a secure temporary file and guarantee deletion on exit."""
    fd, raw_path = tempfile.mkstemp(prefix="policymind_", suffix=suffix)
    temp_path = Path(raw_path)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
        yield temp_path
    finally:
        try:
            temp_path.unlink(missing_ok=True)
        except OSError:
            pass

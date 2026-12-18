"""Policy structure & indicator extraction reusing Sprint 3A normalization."""

import re
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import PolicyDocumentRecord, PolicyIndicatorRecord, PolicyProvisionRecord
from app.nlp.preprocessing.normalizer import normalize_text
from app.repositories.policy_repository import PolicyRepository
from app.schemas.nlp.alignment import PolicyDocumentSchema

POLICY_EXTRACTION_ALGORITHM_VERSION = "pol-extract-6a-v1.0"

_HEADING_RE = re.compile(
    r"^(?:BAB\s+\w+|Pasal\s+\d+|Visi|Misi|Tujuan|Sasaran|Strategi|Arah\s+Kebijakan|Program|Kegiatan|Indikator(?:\s+Kinerja)?)\b[:\s-]*(.*)$",
    re.IGNORECASE,
)
_ELEMENT_MAP = {
    "visi": "vision",
    "misi": "mission",
    "tujuan": "goal",
    "sasaran": "target",
    "strategi": "strategy",
    "arah kebijakan": "policy_direction",
    "program": "program",
    "kegiatan": "activity",
    "indikator": "performance_indicator",
    "indikator kinerja": "performance_indicator",
}
_PAGE_MARKER_RE = re.compile(r"\[Page\s+(\d+)\]", re.IGNORECASE)
_POP_RE = re.compile(
    r"\b(petani\s+kecil|petani|nelayan|masyarakat\s+pedesaan|rumah\s+tangga\s+miskin|kelompok\s+rentan|"
    r"small-scale\s+food\s+producers|rural\s+communities|vulnerable\s+groups)\b",
    re.IGNORECASE,
)


def _infer_element_type(line: str, current_section: str | None) -> str:
    low = line.lower()
    for prefix, etype in _ELEMENT_MAP.items():
        if low.startswith(prefix):
            return etype
    if current_section:
        sec_low = current_section.lower()
        for prefix, etype in _ELEMENT_MAP.items():
            if prefix in sec_low:
                return etype
    return "provision"


def extract_policy_structure(db: Session, policy_id: str) -> PolicyDocumentSchema | None:
    """Extract headings, provisions, tables, and performance indicators with page provenance."""
    repo = PolicyRepository(db)
    doc = repo.get_document(policy_id)
    if doc is None:
        return None

    # Clear prior unvalidated provisions for idempotent re-extraction
    old_provs = db.execute(
        select(PolicyProvisionRecord).where(PolicyProvisionRecord.policy_id == policy_id)
    ).scalars().all()
    for p in old_provs:
        db.delete(p)
    old_inds = db.execute(
        select(PolicyIndicatorRecord).where(PolicyIndicatorRecord.policy_id == policy_id)
    ).scalars().all()
    for i in old_inds:
        db.delete(i)
    db.flush()

    text = doc.raw_text or ""
    if not text.strip():
        doc.extraction_status = "empty_text"
        db.commit()
        return repo.to_schema(doc)

    current_page: int | None = 1
    current_section: str | None = None
    table_idx = 0
    row_idx = 0

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        pm = _PAGE_MARKER_RE.search(line)
        if pm:
            current_page = int(pm.group(1))
            line = _PAGE_MARKER_RE.sub("", line).strip()
            if not line:
                continue

        # Pipe-delimited table row
        if line.startswith("|") and line.endswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if all(set(c) <= {"-", ":"} for c in cells if c):
                continue  # markdown table separator
            if row_idx == 0:
                table_idx += 1
            row_idx += 1
            prov_id = f"PPRV-{uuid.uuid4().hex[:10].upper()}"
            norm = normalize_text(line)
            db.add(
                PolicyProvisionRecord(
                    provision_id=prov_id,
                    policy_id=policy_id,
                    element_type="table_row",
                    section_heading=current_section,
                    page_number=current_page,
                    table_ref=f"table_{table_idx}",
                    row_index=row_idx,
                    original_text=line,
                    normalized_text=norm,
                    target_populations_json=[m.group(1) for m in _POP_RE.finditer(line)],
                    geographic_scope=doc.jurisdiction,
                    temporal_scope=f"{doc.effective_date or ''}..{doc.expiry_date or ''}".strip(".") or None,
                    responsible_institution=doc.issuing_authority,
                    extraction_method="table_row_parser",
                    algorithm_version=POLICY_EXTRACTION_ALGORITHM_VERSION,
                    validation_status="unvalidated",
                )
            )
            if len(cells) >= 2 and cells[0].lower() not in {"indikator", "indicator", "no"}:
                db.add(
                    PolicyIndicatorRecord(
                        policy_indicator_id=f"PIND-{uuid.uuid4().hex[:10].upper()}",
                        policy_id=policy_id,
                        provision_id=prov_id,
                        name=cells[0],
                        target_value=cells[1] if len(cells) > 1 else None,
                        unit=cells[2] if len(cells) > 2 else None,
                        page_number=current_page,
                        validation_status="unvalidated",
                    )
                )
            continue

        row_idx = 0
        hm = _HEADING_RE.match(line)
        if hm:
            current_section = line

        etype = _infer_element_type(line, current_section)
        prov_id = f"PPRV-{uuid.uuid4().hex[:10].upper()}"
        db.add(
            PolicyProvisionRecord(
                provision_id=prov_id,
                policy_id=policy_id,
                element_type=etype,
                section_heading=current_section,
                page_number=current_page,
                original_text=line,
                normalized_text=normalize_text(line),
                target_populations_json=[m.group(1) for m in _POP_RE.finditer(line)],
                geographic_scope=doc.jurisdiction,
                temporal_scope=f"{doc.effective_date or ''}..{doc.expiry_date or ''}".strip(".") or None,
                responsible_institution=doc.issuing_authority,
                extraction_method="rule_based_structure",
                algorithm_version=POLICY_EXTRACTION_ALGORITHM_VERSION,
                validation_status="unvalidated",
            )
        )
        if etype == "performance_indicator":
            ind_name = re.sub(r"^Indikator(?:\s+Kinerja)?[:\s-]*", "", line, flags=re.IGNORECASE).strip()
            if ind_name:
                db.add(
                    PolicyIndicatorRecord(
                        policy_indicator_id=f"PIND-{uuid.uuid4().hex[:10].upper()}",
                        policy_id=policy_id,
                        provision_id=prov_id,
                        name=ind_name,
                        page_number=current_page,
                        validation_status="unvalidated",
                    )
                )

    doc.extraction_status = "extracted"
    db.commit()
    db.refresh(doc)
    return repo.to_schema(doc)

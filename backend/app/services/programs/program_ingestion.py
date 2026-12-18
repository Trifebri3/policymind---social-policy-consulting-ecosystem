"""Program ingestion (manual, CSV, JSON, and document extraction) with provenance."""

import csv
import io
import re
import uuid

from sqlalchemy.orm import Session

from app.db.models import ProgramRecord
from app.nlp.preprocessing.normalizer import normalize_text
from app.repositories.program_repository import ProgramRepository
from app.schemas.nlp.programs import (
    ProgramCreateRequest,
    ProgramImportRequest,
    ProgramImportResponse,
    ProgramSchema,
)
from app.services.programs.duplicate_detector import detect_duplicate_candidates
from app.services.programs.program_normalizer import (
    normalize_currency,
    normalize_location_name,
    normalize_organization_name,
    normalize_program_name,
)

PROGRAM_EXTRACTION_VERSION = "prog-extract-7a-v1.0"


def register_program(db: Session, req: ProgramCreateRequest) -> ProgramSchema:
    """Register a single program, normalize fields, and flag duplicate candidates."""
    prog_id = f"PRG-{uuid.uuid4().hex[:10].upper()}"
    rec = ProgramRecord(
        program_id=prog_id,
        program_code=req.program_code,
        name=req.name.strip(),
        normalized_name=normalize_program_name(req.name),
        description=req.description,
        program_type=req.program_type,
        categories_json=[c.strip().lower() for c in req.categories],
        domains_json=[d.strip().lower() for d in req.domains],
        implementing_orgs_json=[normalize_organization_name(o) for o in req.implementing_organizations],
        funding_orgs_json=[normalize_organization_name(o) for o in req.funding_organizations],
        objectives_json=req.objectives,
        activities_json=req.activities,
        planned_outputs_json=req.planned_outputs,
        intended_outcomes_json=req.intended_outcomes,
        target_population_json=req.target_population,
        locations_json=[normalize_location_name(loc) for loc in req.locations],
        start_date=req.start_date,
        end_date=req.end_date,
        program_status=req.program_status,
        budget=req.budget,
        currency=normalize_currency(req.currency),
        capacity=req.capacity,
        resource_requirements_json=req.resource_requirements,
        issue_ids_json=req.issue_ids,
        cause_ids_json=req.cause_ids,
        intervention_ids_json=req.intervention_ids,
        sdg_target_ids_json=req.sdg_target_ids,
        policy_ids_json=req.policy_ids,
        evidence_ids_json=req.evidence_ids,
        raw_text=req.raw_text,
        source_type=req.source_type,
        validation_status="unvalidated",
        review_status="pending",
        provenance_json={"ingestion_method": req.source_type},
        created_by=req.created_by,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)

    detect_duplicate_candidates(db, rec)
    return ProgramRepository(db).to_schema(rec)


def import_programs(db: Session, req: ProgramImportRequest) -> ProgramImportResponse:
    """Batch-import programs from JSON records or CSV text."""
    records_to_create: list[ProgramCreateRequest] = []
    if req.format == "json":
        for item in req.json_records:
            records_to_create.append(
                item.model_copy(update={"source_type": "json_import", "created_by": req.created_by})
            )
    elif req.format == "csv" and req.csv_text:
        reader = csv.DictReader(io.StringIO(req.csv_text.strip()))
        for row in reader:
            name = (row.get("name") or "").strip()
            if not name:
                continue
            budget_val = float(row["budget"]) if row.get("budget") and row["budget"].strip() else None
            cap_val = int(row["capacity"]) if row.get("capacity") and row["capacity"].strip() else None
            records_to_create.append(
                ProgramCreateRequest(
                    program_code=(row.get("program_code") or None),
                    name=name,
                    description=(row.get("description") or ""),
                    program_type=(row.get("program_type") or "community_development"),
                    domains=[x.strip() for x in (row.get("domains") or "").split(";") if x.strip()],
                    implementing_organizations=[
                        x.strip() for x in (row.get("implementing_organizations") or "").split(";") if x.strip()
                    ],
                    activities=[x.strip() for x in (row.get("activities") or "").split(";") if x.strip()],
                    target_population=[
                        x.strip() for x in (row.get("target_population") or "").split(";") if x.strip()
                    ],
                    locations=[x.strip() for x in (row.get("locations") or "").split(";") if x.strip()],
                    program_status=(row.get("program_status") or "unknown"),  # type: ignore[arg-type]
                    budget=budget_val,
                    currency=(row.get("currency") or "IDR"),
                    capacity=cap_val,
                    source_type="csv_import",
                    created_by=req.created_by,
                )
            )

    imported: list[ProgramSchema] = []
    dup_count = 0
    for r in records_to_create:
        prog = register_program(db, r)
        imported.append(prog)
        dup_count += len(prog.duplicate_candidates)

    return ProgramImportResponse(
        imported_count=len(imported),
        programs=imported,
        duplicate_candidates_flagged=dup_count,
    )


def extract_program_from_text(db: Session, program_id: str) -> ProgramSchema | None:
    """Extract structured objectives, activities, locations, and populations from program raw_text."""
    repo = ProgramRepository(db)
    rec = repo.get_program(program_id)
    if rec is None:
        return None

    text = normalize_text(rec.raw_text or "")
    objectives = list(rec.objectives_json)
    activities = list(rec.activities_json)
    locations = list(rec.locations_json)
    populations = list(rec.target_population_json)

    for line in (rec.raw_text or "").splitlines():
        clean = line.strip()
        if re.match(r"^(?:Tujuan|Objective)[:\s-]+", clean, re.IGNORECASE):
            objectives.append(re.sub(r"^(?:Tujuan|Objective)[:\s-]+", "", clean, flags=re.IGNORECASE).strip())
        elif re.match(r"^(?:Aktivitas|Kegiatan|Activity)[:\s-]+", clean, re.IGNORECASE):
            activities.append(re.sub(r"^(?:Aktivitas|Kegiatan|Activity)[:\s-]+", "", clean, flags=re.IGNORECASE).strip())
        elif re.match(r"^(?:Lokasi|Wilayah|Location)[:\s-]+", clean, re.IGNORECASE):
            loc_val = re.sub(r"^(?:Lokasi|Wilayah|Location)[:\s-]+", "", clean, flags=re.IGNORECASE).strip()
            locations.append(normalize_location_name(loc_val))
        elif re.match(r"^(?:Sasaran|Target\s+Populasi|Population)[:\s-]+", clean, re.IGNORECASE):
            populations.append(
                re.sub(r"^(?:Sasaran|Target\s+Populasi|Population)[:\s-]+", "", clean, flags=re.IGNORECASE).strip()
            )

    rec.objectives_json = list(dict.fromkeys(objectives))
    rec.activities_json = list(dict.fromkeys(activities))
    rec.locations_json = list(dict.fromkeys(locations))
    rec.target_population_json = list(dict.fromkeys(populations))
    rec.provenance_json = {
        **dict(rec.provenance_json),
        "extraction_method": "rule_based_program_extractor",
        "algorithm_version": PROGRAM_EXTRACTION_VERSION,
        "normalized_text_length": len(text),
    }
    db.commit()
    db.refresh(rec)
    return repo.to_schema(rec)

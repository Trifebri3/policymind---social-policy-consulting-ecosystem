"""Duplicate program candidate detector flagging ambiguous pairs for human review."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import ProgramDuplicateCandidateRecord, ProgramRecord
from app.services.entity_resolution.similarity_matcher import compute_string_similarity


def detect_duplicate_candidates(db: Session, new_program: ProgramRecord) -> int:
    """Compare new_program against existing programs and flag duplicate candidates without auto-merging."""
    existing = db.execute(
        select(ProgramRecord).where(ProgramRecord.program_id != new_program.program_id)
    ).scalars().all()

    flagged = 0
    for other in existing:
        reason = ""
        score = 0.0

        if new_program.program_code and other.program_code and new_program.program_code == other.program_code:
            score = 1.0
            reason = f"Exact program_code match ('{new_program.program_code}')."
        else:
            sim = compute_string_similarity(new_program.normalized_name, other.normalized_name)
            same_org = bool(set(new_program.implementing_orgs_json) & set(other.implementing_orgs_json))
            same_loc = bool(set(new_program.locations_json) & set(other.locations_json))
            if sim >= 0.85 or (sim >= 0.65 and same_org and same_loc):
                score = round(sim, 4)
                reason = (
                    f"High name similarity ({score:.2f})"
                    + (" with shared organization" if same_org else "")
                    + (" and shared location" if same_loc else "")
                    + "; flagged for human review."
                )

        if reason:
            db.add(
                ProgramDuplicateCandidateRecord(
                    duplicate_id=f"PDUP-{uuid.uuid4().hex[:10].upper()}",
                    program_a_id=other.program_id,
                    program_b_id=new_program.program_id,
                    similarity_score=score,
                    match_reason=reason,
                    review_status="pending_review",
                )
            )
            flagged += 1

    if flagged:
        db.commit()
    return flagged

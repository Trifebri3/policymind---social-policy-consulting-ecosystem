"""Time-delay assessment for causal relationships without fabricating durations."""

import re
import uuid

from app.schemas.nlp.system_thinking import DelayAssessmentSchema, DelayUnit

_DELAY_PATTERN = re.compile(
    r"(?:setelah|dalam|delay|lag|after|within)\s+(?:sekitar|approximately|about|~)?\s*"
    r"(\d+(?:\.\d+)?)\s*(hari|minggu|bulan|tahun|days?|weeks?|months?|years?)",
    re.IGNORECASE,
)

_UNIT_MAP: dict[str, DelayUnit] = {
    "hari": "day",
    "day": "day",
    "days": "day",
    "minggu": "week",
    "week": "week",
    "weeks": "week",
    "bulan": "month",
    "month": "month",
    "months": "month",
    "tahun": "year",
    "year": "year",
    "years": "year",
}


def assess_delay(
    *,
    relationship_id: str,
    text: str,
    source_id: str | None = None,
    is_expert_estimate: bool = False,
) -> DelayAssessmentSchema:
    """Extract explicit delay duration/unit if stated in text, otherwise return delay_status='unknown'."""
    match = _DELAY_PATTERN.search(text or "")
    if match:
        val = float(match.group(1))
        raw_unit = match.group(2).lower()
        unit = _UNIT_MAP.get(raw_unit)
        status = "estimated" if is_expert_estimate else ("known" if source_id else "estimated")
        return DelayAssessmentSchema(
            delay_id=f"DLY-{uuid.uuid4().hex[:10].upper()}",
            relationship_id=relationship_id,
            delay_status=status,  # type: ignore[arg-type]
            delay_value=val,
            delay_unit=unit,
            delay_source_id=source_id,
            delay_rationale=f"Extracted explicit time lag '{match.group(0)}' from source text.",
            validation_status="draft",
        )

    return DelayAssessmentSchema(
        delay_id=f"DLY-{uuid.uuid4().hex[:10].upper()}",
        relationship_id=relationship_id,
        delay_status="unknown",
        delay_value=None,
        delay_unit=None,
        delay_source_id=source_id,
        delay_rationale="No explicit time-delay duration stated in available sources.",
        validation_status="draft",
    )

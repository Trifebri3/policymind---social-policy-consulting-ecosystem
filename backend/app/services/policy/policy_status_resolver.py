"""Temporal and legal status resolution for current and historical policy retrieval."""

from dataclasses import dataclass
from datetime import date

from app.db.models import PolicyDocumentRecord


@dataclass(frozen=True)
class PolicyStatusResolution:
    is_applicable: bool
    resolved_status: str
    note: str


def _parse_date(val: str | None) -> date | None:
    if not val:
        return None
    try:
        return date.fromisoformat(val[:10])
    except ValueError:
        return None


def resolve_policy_status(
    doc: PolicyDocumentRecord,
    *,
    period_start: date | None = None,
    period_end: date | None = None,
    include_historical: bool = False,
) -> PolicyStatusResolution:
    """Resolve whether a policy document is active or historically applicable for the requested period."""
    eff = _parse_date(doc.effective_date)
    exp = _parse_date(doc.expiry_date)

    if doc.legal_status in {"repealed", "superseded"}:
        if include_historical:
            return PolicyStatusResolution(
                is_applicable=True,
                resolved_status=f"historical_{doc.legal_status}",
                note=f"Document is {doc.legal_status} (included for historical analysis only).",
            )
        return PolicyStatusResolution(
            is_applicable=False,
            resolved_status=doc.legal_status,
            note=f"Excluded because legal_status is {doc.legal_status}.",
        )

    if doc.legal_status == "expired" or (exp and period_start and exp < period_start):
        if include_historical:
            return PolicyStatusResolution(
                is_applicable=True,
                resolved_status="historical_expired",
                note="Policy expired prior to requested period; included for historical comparison.",
            )
        return PolicyStatusResolution(
            is_applicable=False,
            resolved_status="expired",
            note="Policy expired prior to requested analysis period.",
        )

    if eff and period_end and eff > period_end:
        return PolicyStatusResolution(
            is_applicable=False,
            resolved_status="not_yet_effective",
            note="Policy effective_date is after requested analysis period.",
        )

    if doc.legal_status == "unknown":
        return PolicyStatusResolution(
            is_applicable=True,
            resolved_status="uncertain_status",
            note="Legal status is unverified/unknown in repository.",
        )

    return PolicyStatusResolution(
        is_applicable=True,
        resolved_status=doc.legal_status,
        note="Applicable for requested analysis scope.",
    )

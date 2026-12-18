"""Publication eligibility and 4-layer governance rules."""

from dataclasses import dataclass
from typing import Any

_APPROVED_REVIEW = {"approved", "edited", "reviewed", "verified", "expert_validated"}


@dataclass(frozen=True)
class EligibilityResult:
    eligible: bool
    reason: str


def check_publication_eligibility(
    *,
    item_type: str,
    source_type: str,
    review_status: str,
    verification_status: str,
    provenance: dict[str, Any],
    allow_hypothesis: bool = True,
) -> EligibilityResult:
    """Enforce publication rules across entities, relations, claims, evidence, and documents."""
    if source_type == "synthetic":
        return EligibilityResult(
            eligible=False,
            reason="Synthetic records are never eligible for Trusted Knowledge publication.",
        )

    if review_status == "rejected":
        return EligibilityResult(eligible=False, reason="Rejected records cannot be published.")

    if item_type in {"entity", "relation"}:
        if review_status not in _APPROVED_REVIEW:
            return EligibilityResult(
                eligible=False,
                reason=f"{item_type.capitalize()} must be reviewed/approved before publication (current: '{review_status}').",
            )
        if item_type == "relation" and not provenance.get("document_id"):
            return EligibilityResult(eligible=False, reason="Relation lacks traceable document_id provenance.")

    elif item_type == "claim":
        if review_status not in _APPROVED_REVIEW:
            return EligibilityResult(
                eligible=False,
                reason=f"Claim must be reviewed/approved before publication (current: '{review_status}').",
            )
        if not allow_hypothesis and verification_status != "verified":
            return EligibilityResult(
                eligible=False,
                reason="Unverified claim requires allow_hypothesis=True to publish as a labeled hypothesis.",
            )

    elif item_type == "evidence":
        if not provenance.get("document_id"):
            return EligibilityResult(eligible=False, reason="Evidence lacks traceable document_id provenance.")

    return EligibilityResult(eligible=True, reason="Eligible for Trusted Knowledge publication.")

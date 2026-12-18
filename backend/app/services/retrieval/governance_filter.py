"""Application-layer governance filtering for retrieval results."""

from app.schemas.nlp.retrieval import RetrievalFilters

APPROVED_STATUSES = {"approved", "reviewed", "verified", "expert_validated"}


def passes_governance_filter(
    *,
    content_type: str,
    language: str,
    domain: str | None,
    source_type: str,
    validation_status: str,
    document_id: str,
    filters: RetrievalFilters,
) -> bool:
    """Enforce governance, synthetic-data isolation, and metadata filters in the app layer."""
    if not filters.include_synthetic and source_type == "synthetic":
        return False

    if filters.validation_status:
        allowed_statuses = {s.strip().lower() for s in filters.validation_status}
        if validation_status.lower() not in allowed_statuses:
            return False
    elif not filters.include_unvalidated:
        if validation_status.lower() not in APPROVED_STATUSES:
            return False

    if filters.content_types and content_type not in filters.content_types:
        return False
    if filters.languages and language not in filters.languages:
        return False
    if filters.domains and (domain is None or domain not in filters.domains):
        return False
    if filters.source_type and source_type not in filters.source_type:
        return False
    if filters.document_id and document_id != filters.document_id:
        return False

    return True

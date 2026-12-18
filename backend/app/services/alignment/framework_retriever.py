"""Framework and policy retriever filtering by version, jurisdiction, level, and effective period."""

from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.db.models import PolicyDocumentRecord
from app.repositories.policy_repository import PolicyRepository
from app.repositories.sdg_repository import SDGRepository
from app.schemas.nlp.alignment import (
    AlignmentAnalyzeRequest,
    PolicyIndicatorSchema,
    PolicyProvisionSchema,
    SDGIndicatorSchema,
    SDGTargetSchema,
)
from app.services.policy.policy_status_resolver import PolicyStatusResolution, resolve_policy_status


@dataclass
class RetrievedPolicyBundle:
    document: PolicyDocumentRecord
    status_resolution: PolicyStatusResolution
    provisions: list[PolicyProvisionSchema] = field(default_factory=list)
    indicators: list[PolicyIndicatorSchema] = field(default_factory=list)


@dataclass
class RetrievedFrameworks:
    framework_found: bool
    sdg_targets: list[SDGTargetSchema] = field(default_factory=list)
    sdg_indicators_by_target: dict[str, list[SDGIndicatorSchema]] = field(default_factory=dict)
    policies: list[RetrievedPolicyBundle] = field(default_factory=list)


def retrieve_frameworks_and_policies(
    db: Session,
    req: AlignmentAnalyzeRequest,
) -> RetrievedFrameworks:
    """Retrieve versioned SDG targets/indicators and applicable policy documents."""
    sdg_repo = SDGRepository(db)
    fw = sdg_repo.get_framework_by_version(req.framework_version)
    targets: list[SDGTargetSchema] = []
    ind_map: dict[str, list[SDGIndicatorSchema]] = {}
    if fw is not None:
        targets = sdg_repo.list_targets_by_framework(fw.framework_id)
        for t in targets:
            ind_map[t.target_id] = sdg_repo.list_indicators_by_target(t.target_id)

    pol_repo = PolicyRepository(db)
    docs, _ = pol_repo.list_documents(country=req.country, page=1, page_size=200)

    p_start = req.analysis_period.start if req.analysis_period else None
    p_end = req.analysis_period.end if req.analysis_period else None

    bundles: list[RetrievedPolicyBundle] = []
    for doc in docs:
        if req.policy_level_filters and doc.policy_level not in req.policy_level_filters:
            continue
        if req.domain_filters and doc.domain and doc.domain not in req.domain_filters:
            continue
        if req.require_verified_sources and doc.verification_status != "verified":
            continue

        status_res = resolve_policy_status(
            doc,
            period_start=p_start,
            period_end=p_end,
            include_historical=req.include_historical_policies,
        )
        if not status_res.is_applicable:
            continue

        bundles.append(
            RetrievedPolicyBundle(
                document=doc,
                status_resolution=status_res,
                provisions=pol_repo.get_provisions(doc.policy_id),
                indicators=pol_repo.get_indicators(doc.policy_id),
            )
        )

    return RetrievedFrameworks(
        framework_found=fw is not None,
        sdg_targets=targets,
        sdg_indicators_by_target=ind_map,
        policies=bundles,
    )

"""Evidence-backed policy overlap, trade-off, and inconsistency detector."""

import re
import uuid

from app.schemas.nlp.alignment import PolicyConflictSchema
from app.services.alignment.framework_retriever import RetrievedPolicyBundle

_EXPANSION_RE = re.compile(
    r"\b(?:meningkatkan\s+produksi|peningkatan\s+produksi|ekspansi\s+lahan|intensifikasi|"
    r"increase\s+production|expand\s+agricultural)\b",
    re.IGNORECASE,
)
_RESTRICTION_RE = re.compile(
    r"\b(?:pembatasan\s+penggunaan\s+air|pembatasan\s+air|larangan|moratorium|restrict\w*\s+water|limit\s+water)\b",
    re.IGNORECASE,
)


def detect_policy_conflicts_and_overlaps(
    policies: list[RetrievedPolicyBundle],
) -> list[PolicyConflictSchema]:
    """Compare retrieved policy provisions to detect overlaps and potential trade-offs/inconsistencies."""
    conflicts: list[PolicyConflictSchema] = []
    if len(policies) < 2:
        return conflicts

    for i in range(len(policies)):
        for j in range(i + 1, len(policies)):
            pa = policies[i]
            pb = policies[j]

            # 1. Check potential trade-off: production expansion vs water restriction
            exp_provs = [p for p in pa.provisions if _EXPANSION_RE.search(p.original_text)]
            res_provs = [p for p in pb.provisions if _RESTRICTION_RE.search(p.original_text)]
            if not (exp_provs and res_provs):
                exp_provs = [p for p in pb.provisions if _EXPANSION_RE.search(p.original_text)]
                res_provs = [p for p in pa.provisions if _RESTRICTION_RE.search(p.original_text)]

            if exp_provs and res_provs:
                conflicts.append(
                    PolicyConflictSchema(
                        conflict_id=f"CONF-{uuid.uuid4().hex[:10].upper()}",
                        conflict_type="potential_trade_off",
                        policy_ids=[pa.document.policy_id, pb.document.policy_id],
                        provision_ids=[exp_provs[0].provision_id, res_provs[0].provision_id],
                        comparison_rationale=(
                            f"'{pa.document.title}' and '{pb.document.title}' contain provisions for "
                            "production expansion and resource/water restriction that may create a "
                            "trade-off unless coordinated."
                        ),
                        supporting_excerpts=[exp_provs[0].original_text, res_provs[0].original_text],
                        uncertainty="Candidate trade-off only; requires expert review of operational guidelines.",
                        review_status="pending_review",
                    )
                )
                continue

            # 2. Check domain + target population overlap across different authorities
            pops_a = {pop.lower() for p in pa.provisions for pop in p.target_populations}
            pops_b = {pop.lower() for p in pb.provisions for pop in p.target_populations}
            shared_pops = pops_a & pops_b
            if shared_pops and pa.document.domain == pb.document.domain and pa.document.domain is not None:
                conflicts.append(
                    PolicyConflictSchema(
                        conflict_id=f"CONF-{uuid.uuid4().hex[:10].upper()}",
                        conflict_type="policy_overlap",
                        policy_ids=[pa.document.policy_id, pb.document.policy_id],
                        provision_ids=[
                            pa.provisions[0].provision_id if pa.provisions else "",
                            pb.provisions[0].provision_id if pb.provisions else "",
                        ],
                        comparison_rationale=(
                            f"Both policies target overlapping population(s) ({', '.join(sorted(shared_pops))}) "
                            f"within domain '{pa.document.domain}'."
                        ),
                        supporting_excerpts=[
                            pa.provisions[0].original_text if pa.provisions else pa.document.title,
                            pb.provisions[0].original_text if pb.provisions else pb.document.title,
                        ],
                        uncertainty="Overlap may be complementary or redundant; verify institutional mandates.",
                        review_status="pending_review",
                    )
                )

    return conflicts

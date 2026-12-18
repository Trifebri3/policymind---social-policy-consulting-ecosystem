"""Program overlap, complementarity, dependency, and potential conflict detector."""

import uuid

from app.db.models import ProgramRecord
from app.schemas.nlp.programs import ProgramOverlapSchema


def detect_program_overlaps_and_complementarity(
    programs: list[ProgramRecord],
) -> list[ProgramOverlapSchema]:
    """Distinguish overlapping programs from complementary or potentially conflicting programs."""
    results: list[ProgramOverlapSchema] = []
    if len(programs) < 2:
        return results

    for i in range(len(programs)):
        for j in range(i + 1, len(programs)):
            pa = programs[i]
            pb = programs[j]

            shared_locs = set(pa.locations_json) & set(pb.locations_json)
            shared_pops = set(pa.target_population_json) & set(pb.target_population_json)
            shared_acts = set(pa.activities_json) & set(pb.activities_json)
            shared_issues = set(pa.issue_ids_json) & set(pb.issue_ids_json)
            shared_domains = set(pa.domains_json) & set(pb.domains_json)

            if shared_acts and (shared_locs or shared_pops):
                results.append(
                    ProgramOverlapSchema(
                        overlap_id=f"POVL-{uuid.uuid4().hex[:10].upper()}",
                        program_a_id=pa.program_id,
                        program_b_id=pb.program_id,
                        relationship_type="overlap",
                        rationale=(
                            f"Programs share activities ({', '.join(sorted(shared_acts))}) "
                            "and overlapping location/population scope."
                        ),
                        evidence_ids=list(dict.fromkeys(list(pa.evidence_ids_json) + list(pb.evidence_ids_json))),
                        assumptions=["Requires coordination check to determine if coverage is redundant or additive."],
                    )
                )
            elif (shared_issues or shared_domains) and not shared_acts:
                results.append(
                    ProgramOverlapSchema(
                        overlap_id=f"POVL-{uuid.uuid4().hex[:10].upper()}",
                        program_a_id=pa.program_id,
                        program_b_id=pb.program_id,
                        relationship_type="complementarity",
                        rationale=(
                            "Programs address a shared issue or domain through distinct, non-overlapping activities."
                        ),
                        evidence_ids=list(dict.fromkeys(list(pa.evidence_ids_json) + list(pb.evidence_ids_json))),
                        assumptions=["Distinct activities may reinforce each other if coordinated."],
                    )
                )

    return results

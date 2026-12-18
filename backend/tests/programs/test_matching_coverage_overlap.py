"""Tests for hybrid matching, unknown preservation, coverage gaps, and overlap vs complementarity (Sprint 7A)."""

from app.schemas.nlp.programs import (
    ProgramCompareRequest,
    ProgramCreateRequest,
    ProgramMatchAnalyzeRequest,
)
from app.services.programs.comparison_engine import compare_matched_programs
from app.services.programs.matching_engine import evaluate_program_match
from app.services.programs.overlap_detector import detect_program_overlaps_and_complementarity
from app.services.programs.program_ingestion import register_program


def test_matching_preserves_unknown_for_missing_metadata(prog_client):
    with prog_client.app.state.db.session_factory() as db:
        p = register_program(
            db,
            ProgramCreateRequest(
                name="Program Pelatihan Ketahanan Pangan",
                program_type="community_development",
                domains=["food_security"],
                activities=["Pelatihan petani"],
                program_status="active",
                # locations, target_population, capacity, start_date omitted intentionally
            ),
        )
        from app.repositories.program_repository import ProgramRepository

        rec = ProgramRepository(db).get_program(p.program_id)
        assert rec is not None

        req = ProgramMatchAnalyzeRequest(issue_id="ISS-FOD-7A", location="Kabupaten Tasikmalaya")
        cand = evaluate_program_match(
            analysis_id="PM-1",
            program=rec,
            req=req,
            issue_terms=["Ketahanan Pangan Pedesaan"],
            cause_ids=[],
            cause_terms=[],
            intervention_ids=[],
            intervention_terms=["Pelatihan petani"],
        )
        assert cand is not None
        assert cand.dimensions["geographic_fit"].result == "unknown"
        assert cand.dimensions["capacity_fit"].result == "unknown"
        assert cand.dimensions["evidence_quality"].result == "unknown"

        cmp_res = compare_matched_programs(
            req=ProgramCompareRequest(analysis_id="PM-1", program_ids=[p.program_id], ranked=False),
            candidates=[cand],
        )
        assert cmp_res.ranked is False
        assert cmp_res.rows[0]["composite_score"] is None


def test_overlap_vs_complementarity(prog_client):
    with prog_client.app.state.db.session_factory() as db:
        p_train = register_program(
            db,
            ProgramCreateRequest(
                name="Program A Pelatihan Petani",
                program_type="community_development",
                domains=["food_security"],
                activities=["Pelatihan petani"],
                locations=["Kabupaten Tasikmalaya"],
                target_population=["Petani kecil"],
                program_status="active",
            ),
        )
        p_irrig = register_program(
            db,
            ProgramCreateRequest(
                name="Program B Infrastruktur Irigasi",
                program_type="infrastructure_program",
                domains=["food_security"],
                activities=["Rehabilitasi saluran irigasi"],
                locations=["Kabupaten Tasikmalaya"],
                target_population=["Petani kecil"],
                program_status="active",
            ),
        )
        from app.repositories.program_repository import ProgramRepository

        repo = ProgramRepository(db)
        recs = [repo.get_program(p_train.program_id), repo.get_program(p_irrig.program_id)]
        ovs = detect_program_overlaps_and_complementarity(recs)  # type: ignore[arg-type]
        assert len(ovs) == 1
        assert ovs[0].relationship_type == "complementarity"

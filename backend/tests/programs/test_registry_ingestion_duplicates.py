"""Tests for Program Registry CRUD, normalization, CSV/JSON ingestion, and duplicate flagging (Sprint 7A)."""

from app.schemas.nlp.programs import ProgramCreateRequest, ProgramImportRequest
from app.services.programs.program_ingestion import (
    extract_program_from_text,
    import_programs,
    register_program,
)


def test_normalization_and_duplicate_candidate_flagging(prog_client):
    with prog_client.app.state.db.session_factory() as db:
        p1 = register_program(
            db,
            ProgramCreateRequest(
                program_code="PRG-TANI-01",
                name="Program Pemberdayaan Petani Pedesaan",
                program_type="community_development",
                implementing_organizations=["Pemkab Tasikmalaya"],
                locations=["Kab. Tasikmalaya"],
                currency="rp",
                program_status="active",
            ),
        )
        assert p1.implementing_organizations == ["Pemerintah Kabupaten Tasikmalaya"]
        assert p1.locations == ["Kabupaten Tasikmalaya"]
        assert p1.currency == "IDR"
        assert p1.validation_status == "unvalidated"

        # Register near-duplicate without auto-merging
        p2 = register_program(
            db,
            ProgramCreateRequest(
                program_code="PRG-TANI-01",
                name="Program Pemberdayaan Petani Pedesaan Tahap II",
                program_type="community_development",
                implementing_organizations=["Pemkab Tasikmalaya"],
                locations=["Kab. Tasikmalaya"],
            ),
        )
        assert p2.program_id != p1.program_id
        assert len(p2.duplicate_candidates) == 1
        assert p2.duplicate_candidates[0].program_a_id == p1.program_id


def test_csv_json_import_and_text_extraction(prog_client):
    csv_text = (
        "program_code,name,program_type,domains,locations,program_status,budget\n"
        "PRG-CSV-1,Rehabilitasi Irigasi Desa,infrastructure_program,food_security;agriculture,Kabupaten Bandung,active,250000000\n"
    )
    with prog_client.app.state.db.session_factory() as db:
        res = import_programs(db, ProgramImportRequest(format="csv", csv_text=csv_text))
        assert res.imported_count == 1
        assert res.programs[0].budget == 250000000.0

        p_doc = register_program(
            db,
            ProgramCreateRequest(
                name="Program Ekstraksi Dokumen",
                program_type="government_program",
                raw_text=(
                    "Tujuan: Meningkatkan ketahanan pangan desa.\n"
                    "Aktivitas: Pelatihan budidaya dan irigasi.\n"
                    "Lokasi: Kab. Garut\n"
                    "Sasaran: Petani kecil\n"
                ),
            ),
        )
        extracted = extract_program_from_text(db, p_doc.program_id)
        assert extracted is not None
        assert "Meningkatkan ketahanan pangan desa." in extracted.objectives
        assert "Kabupaten Garut" in extracted.locations
        assert "Petani kecil" in extracted.target_population

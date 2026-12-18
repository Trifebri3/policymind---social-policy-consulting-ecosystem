"""Fixtures for Sprint 8B Decision Synthesis & Report Intelligence tests."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.core.config import Settings
from app.main import create_app
from app.schemas.nlp.graph import GraphNodeSchema, GraphRelationshipSchema
from app.schemas.nlp.programs import ProgramCreateRequest
from app.services.graph.graph_repository import InMemoryGraphRepository
from app.services.programs.program_ingestion import register_program
from app.services.sdg.framework_importer import (
    get_official_un_sdg_sample_payload,
    import_sdg_framework,
)


def build_synth_graph() -> InMemoryGraphRepository:
    repo = InMemoryGraphRepository()
    repo.upsert_node(
        GraphNodeSchema(
            id="ISS-FOD-8B",
            canonical_name="Penurunan Produktivitas Pertanian dan Risiko Banjir",
            node_type="Issue",
            domain="food_security",
            validation_status="approved",
            source_type="uploaded_document",
        )
    )
    repo.upsert_node(
        GraphNodeSchema(
            id="CAU-CLM-8B",
            canonical_name="Gangguan Infrastruktur Irigasi dan Curah Hujan",
            node_type="Cause",
            domain="food_security",
            validation_status="approved",
            source_type="uploaded_document",
        )
    )
    repo.upsert_relationship(
        GraphRelationshipSchema(
            relationship_id="R-8B-1",
            source_node_id="CAU-CLM-8B",
            target_node_id="ISS-FOD-8B",
            relationship_type="MAY_CONTRIBUTE_TO",
            document_id="DOC-8B-1",
            evidence_id="EVD-8B-1",
            causal_status="reported_causal_claim",
            validation_status="approved",
        )
    )
    return repo


@pytest.fixture()
def synth_settings(tmp_path: Path) -> Settings:
    db_file = tmp_path / "synth_test.db"
    return Settings(
        app_env="test",
        database_url=f"sqlite:///{db_file.as_posix()}",
        qdrant_use_in_memory=True,
    )


@pytest.fixture()
def synth_client(synth_settings: Settings):
    app = create_app(synth_settings)
    with TestClient(app) as client:
        app.state.graph_repo = build_synth_graph()
        with app.state.db.session_factory() as db:
            import_sdg_framework(db, get_official_un_sdg_sample_payload("UN-SDG-2015-v1"))
            register_program(
                db,
                ProgramCreateRequest(
                    program_code="PRG-8B-01",
                    name="Program Irigasi dan Ketahanan Pangan Kabupaten",
                    program_type="infrastructure_program",
                    domains=["food_security"],
                    activities=["Rehabilitasi irigasi", "Pendampingan petani"],
                    locations=["Kabupaten Tasikmalaya"],
                    program_status="active",
                    budget=5.0,
                    issue_ids=["ISS-FOD-8B"],
                ),
            )
        yield client

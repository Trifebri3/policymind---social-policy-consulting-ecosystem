"""Controlled Knowledge Graph fixtures for Sprint 5B System Thinking tests."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.core.config import Settings
from app.main import create_app
from app.schemas.nlp.graph import GraphNodeSchema, GraphRelationshipSchema
from app.services.graph.graph_repository import InMemoryGraphRepository


def build_system_thinking_graph() -> InMemoryGraphRepository:
    """Build controlled graph with:
    - Reinforcing loop: Productivity -> Farmer Income -> Investment Capacity -> Productivity
    - Balancing loop: Water Use -> Water Reserve Pressure -> Water Restriction Effort -> Water Use (-)
    - Pure actor/location nodes (should be excluded from conceptual variables)
    - Association-only edge (polarity unknown)
    """
    repo = InMemoryGraphRepository()

    nodes = [
        GraphNodeSchema(
            id="ISS-AGR",
            canonical_name="Ketahanan Pangan",
            node_type="Issue",
            domain="food_security",
            validation_status="approved",
            source_type="uploaded_document",
        ),
        GraphNodeSchema(
            id="VAR-PROD",
            canonical_name="Produktivitas pertanian",
            node_type="Cause",
            domain="food_security",
            validation_status="approved",
            source_type="uploaded_document",
        ),
        GraphNodeSchema(
            id="VAR-INC",
            canonical_name="Pendapatan petani",
            node_type="Impact",
            domain="economy",
            validation_status="approved",
            source_type="uploaded_document",
        ),
        GraphNodeSchema(
            id="VAR-INV",
            canonical_name="Kemampuan investasi pertanian",
            node_type="Cause",
            domain="economy",
            validation_status="approved",
            source_type="uploaded_document",
        ),
        GraphNodeSchema(
            id="VAR-WUSE",
            canonical_name="Penggunaan air",
            node_type="Cause",
            domain="environment",
            validation_status="approved",
            source_type="uploaded_document",
        ),
        GraphNodeSchema(
            id="VAR-WPRS",
            canonical_name="Tekanan terhadap cadangan air",
            node_type="Impact",
            domain="environment",
            validation_status="approved",
            source_type="uploaded_document",
        ),
        GraphNodeSchema(
            id="VAR-WRST",
            canonical_name="Upaya pembatasan penggunaan air",
            node_type="Policy",
            domain="governance",
            validation_status="approved",
            source_type="uploaded_document",
        ),
        GraphNodeSchema(
            id="ACT-FARMER",
            canonical_name="Kelompok tani",
            node_type="Entity",
            domain="food_security",
            validation_status="approved",
            source_type="uploaded_document",
        ),
        GraphNodeSchema(
            id="LOC-TASIK",
            canonical_name="Kabupaten Tasikmalaya",
            node_type="Location",
            domain="food_security",
            validation_status="approved",
            source_type="uploaded_document",
        ),
    ]
    for n in nodes:
        repo.upsert_node(n)

    rels = [
        # Reinforcing loop (all positive)
        GraphRelationshipSchema(
            relationship_id="SR-1",
            source_node_id="VAR-PROD",
            target_node_id="VAR-INC",
            relationship_type="MAY_CONTRIBUTE_TO",
            document_id="DOC-ST-1",
            evidence_id="EVD-ST-1",
            source_quote="Peningkatan produktivitas pertanian meningkatkan pendapatan petani setelah 3 bulan panen.",
            causal_status="reported_causal_claim",
            validation_status="approved",
        ),
        GraphRelationshipSchema(
            relationship_id="SR-2",
            source_node_id="VAR-INC",
            target_node_id="VAR-INV",
            relationship_type="MAY_CONTRIBUTE_TO",
            document_id="DOC-ST-1",
            evidence_id="EVD-ST-2",
            source_quote="Peningkatan pendapatan petani mendorong kemampuan investasi pertanian.",
            causal_status="mechanism_hypothesis",
            validation_status="approved",
        ),
        GraphRelationshipSchema(
            relationship_id="SR-3",
            source_node_id="VAR-INV",
            target_node_id="VAR-PROD",
            relationship_type="MAY_CONTRIBUTE_TO",
            document_id="DOC-ST-2",
            evidence_id="EVD-ST-3",
            source_quote="Kemampuan investasi pertanian meningkatkan produktivitas pertanian.",
            causal_status="reported_causal_claim",
            validation_status="approved",
        ),
        # Link to target issue
        GraphRelationshipSchema(
            relationship_id="SR-4",
            source_node_id="VAR-PROD",
            target_node_id="ISS-AGR",
            relationship_type="MAY_CONTRIBUTE_TO",
            document_id="DOC-ST-1",
            evidence_id="EVD-ST-4",
            source_quote="Produktivitas pertanian meningkatkan ketahanan pangan.",
            causal_status="reported_causal_claim",
            validation_status="approved",
        ),
        # Balancing loop (one negative edge)
        GraphRelationshipSchema(
            relationship_id="SB-1",
            source_node_id="VAR-WUSE",
            target_node_id="VAR-WPRS",
            relationship_type="MAY_CONTRIBUTE_TO",
            document_id="DOC-ST-3",
            evidence_id="EVD-ST-5",
            source_quote="Penggunaan air meningkatkan tekanan terhadap cadangan air.",
            causal_status="reported_causal_claim",
            validation_status="approved",
        ),
        GraphRelationshipSchema(
            relationship_id="SB-2",
            source_node_id="VAR-WPRS",
            target_node_id="VAR-WRST",
            relationship_type="MAY_CONTRIBUTE_TO",
            document_id="DOC-ST-3",
            evidence_id="EVD-ST-6",
            source_quote="Tekanan terhadap cadangan air mendorong upaya pembatasan penggunaan air.",
            causal_status="mechanism_hypothesis",
            validation_status="approved",
        ),
        GraphRelationshipSchema(
            relationship_id="SB-3",
            source_node_id="VAR-WRST",
            target_node_id="VAR-WUSE",
            relationship_type="MITIGATES",
            document_id="DOC-ST-3",
            evidence_id="EVD-ST-7",
            source_quote="Upaya pembatasan penggunaan air menurunkan penggunaan air.",
            causal_status="reported_causal_claim",
            validation_status="approved",
        ),
        # Connect balancing cluster to productivity via association_only
        GraphRelationshipSchema(
            relationship_id="SA-1",
            source_node_id="VAR-WUSE",
            target_node_id="VAR-PROD",
            relationship_type="ASSOCIATED_WITH",
            document_id="DOC-ST-4",
            evidence_id=None,
            source_quote="Penggunaan air berkaitan dengan produktivitas pertanian.",
            causal_status="association",
            validation_status="approved",
        ),
    ]
    for r in rels:
        repo.upsert_relationship(r)

    return repo


@pytest.fixture()
def st_settings(tmp_path: Path) -> Settings:
    db_file = tmp_path / "st_test.db"
    return Settings(
        app_env="test",
        database_url=f"sqlite:///{db_file.as_posix()}",
        qdrant_use_in_memory=True,
    )


@pytest.fixture()
def st_client(st_settings: Settings):
    app = create_app(st_settings)
    with TestClient(app) as client:
        app.state.graph_repo = build_system_thinking_graph()
        yield client

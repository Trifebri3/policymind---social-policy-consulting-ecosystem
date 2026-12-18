"""Deterministic fixtures for Sprint 5A Root Cause Analysis Engine tests."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.core.config import Settings
from app.db.models import ClaimEvidenceLinkRecord, ClaimRecord, EvidenceRecord
from app.main import create_app
from app.schemas.nlp.graph import GraphNodeSchema, GraphRelationshipSchema
from app.services.graph.graph_repository import InMemoryGraphRepository


def build_rca_graph() -> InMemoryGraphRepository:
    """Build deterministic Knowledge Graph with ambiguous issues, multi-hop causes, symptoms, and unvalidated nodes."""
    repo = InMemoryGraphRepository()

    nodes = [
        GraphNodeSchema(
            id="ISS-FOD-RUR",
            canonical_name="Ketahanan Pangan Pedesaan",
            node_type="Issue",
            domain="food_security",
            validation_status="approved",
            source_type="uploaded_document",
        ),
        GraphNodeSchema(
            id="ISS-FOD-URB",
            canonical_name="Ketahanan Pangan Perkotaan",
            node_type="Issue",
            domain="food_security",
            validation_status="approved",
            source_type="uploaded_document",
        ),
        GraphNodeSchema(
            id="CAU-LOG",
            canonical_name="Keterbatasan infrastruktur logistik",
            node_type="Cause",
            domain="food_security",
            validation_status="approved",
            source_type="uploaded_document",
        ),
        GraphNodeSchema(
            id="CAU-DST",
            canonical_name="Gangguan distribusi pangan",
            node_type="Cause",
            domain="food_security",
            validation_status="approved",
            source_type="uploaded_document",
        ),
        GraphNodeSchema(
            id="IMP-PRC",
            canonical_name="Kenaikan harga pangan konsumen",
            node_type="Impact",
            domain="food_security",
            validation_status="approved",
            source_type="uploaded_document",
        ),
        GraphNodeSchema(
            id="CAU-ASSOC",
            canonical_name="Fluktuasi cuaca musiman",
            node_type="Cause",
            domain="food_security",
            validation_status="approved",
            source_type="uploaded_document",
        ),
        GraphNodeSchema(
            id="CAU-VAL",
            canonical_name="Degradasi lahan tervalidasi",
            node_type="Cause",
            domain="food_security",
            validation_status="approved",
            source_type="uploaded_document",
        ),
        GraphNodeSchema(
            id="CAU-UNV",
            canonical_name="Faktor belum tervalidasi",
            node_type="Cause",
            domain="food_security",
            validation_status="unvalidated",
            source_type="extracted",
        ),
        GraphNodeSchema(
            id="CAU-SYN",
            canonical_name="Faktor sintetis",
            node_type="Cause",
            domain="food_security",
            validation_status="approved",
            source_type="synthetic",
        ),
    ]
    for node in nodes:
        repo.upsert_node(node)

    rels = [
        GraphRelationshipSchema(
            relationship_id="R-LOG-DST",
            source_node_id="CAU-LOG",
            target_node_id="CAU-DST",
            relationship_type="MAY_CONTRIBUTE_TO",
            document_id="DOC-RCA-1",
            evidence_id="EVD-LOG",
            causal_status="mechanism_hypothesis",
            validation_status="approved",
            temporal_scope="2024-2026",
            geographic_scope="Kabupaten Tasikmalaya",
        ),
        GraphRelationshipSchema(
            relationship_id="R-DST-FOD",
            source_node_id="CAU-DST",
            target_node_id="ISS-FOD-RUR",
            relationship_type="MAY_CONTRIBUTE_TO",
            document_id="DOC-RCA-1",
            evidence_id="EVD-DST",
            causal_status="reported_causal_claim",
            validation_status="approved",
            temporal_scope="2024-2026",
            geographic_scope="Kabupaten Tasikmalaya",
        ),
        GraphRelationshipSchema(
            relationship_id="R-PRC-FOD",
            source_node_id="IMP-PRC",
            target_node_id="ISS-FOD-RUR",
            relationship_type="AFFECTS",
            document_id="DOC-RCA-2",
            evidence_id="EVD-PRC",
            causal_status="association",
            validation_status="approved",
            temporal_scope="2025",
            geographic_scope="Kabupaten Tasikmalaya",
        ),
        GraphRelationshipSchema(
            relationship_id="R-ASSOC-FOD",
            source_node_id="CAU-ASSOC",
            target_node_id="ISS-FOD-RUR",
            relationship_type="ASSOCIATED_WITH",
            document_id="DOC-RCA-2",
            evidence_id=None,
            causal_status="association",
            validation_status="approved",
            temporal_scope="2020",
            geographic_scope="Jawa Barat",
        ),
        GraphRelationshipSchema(
            relationship_id="R-VAL-FOD",
            source_node_id="CAU-VAL",
            target_node_id="ISS-FOD-RUR",
            relationship_type="CAUSES",
            document_id="DOC-RCA-3",
            evidence_id="EVD-VAL",
            causal_status="expert_validated",
            validation_status="approved",
            temporal_scope="2025-2026",
            geographic_scope="Kabupaten Tasikmalaya",
        ),
        GraphRelationshipSchema(
            relationship_id="R-UNV-FOD",
            source_node_id="CAU-UNV",
            target_node_id="ISS-FOD-RUR",
            relationship_type="MAY_CONTRIBUTE_TO",
            document_id="DOC-RCA-4",
            evidence_id="EVD-UNV",
            causal_status="reported_causal_claim",
            validation_status="unvalidated",
            source_type="extracted",
            temporal_scope="2025",
            geographic_scope="Kabupaten Tasikmalaya",
        ),
        GraphRelationshipSchema(
            relationship_id="R-SYN-FOD",
            source_node_id="CAU-SYN",
            target_node_id="ISS-FOD-RUR",
            relationship_type="MAY_CONTRIBUTE_TO",
            document_id="DOC-RCA-SYN",
            evidence_id="EVD-SYN",
            causal_status="reported_causal_claim",
            validation_status="approved",
            source_type="synthetic",
            temporal_scope="2025",
            geographic_scope="Kabupaten Tasikmalaya",
        ),
    ]
    for rel in rels:
        repo.upsert_relationship(rel)

    return repo


@pytest.fixture()
def rca_settings(tmp_path: Path) -> Settings:
    """Test settings using isolated SQLite DB and in-memory graph."""
    db_file = tmp_path / "rca_test.db"
    return Settings(
        app_env="test",
        database_url=f"sqlite:///{db_file.as_posix()}",
        qdrant_use_in_memory=True,
    )


@pytest.fixture()
def rca_client(rca_settings: Settings):
    """FastAPI TestClient with seeded InMemoryGraphRepository and SQLite evidence records."""
    app = create_app(rca_settings)
    with TestClient(app) as client:
        app.state.graph_repo = build_rca_graph()
        session_factory = app.state.db.session_factory
        with session_factory() as db:
            db.add_all(
                [
                    ClaimRecord(
                        claim_id="CLM-RCA-1",
                        document_id="DOC-RCA-1",
                        chunk_id="CHK-RCA-1",
                        sentence_id="SEN-1",
                        claim_hash="hash-clm-rca-1",
                        claim_text="Keterbatasan infrastruktur logistik mengganggu distribusi pangan.",
                        normalized_claim="keterbatasan infrastruktur logistik mengganggu distribusi pangan",
                        claim_type="causal",
                        modality="possible",
                        polarity="positive",
                        algorithm_version="3e-v1",
                    ),
                    ClaimRecord(
                        claim_id="CLM-RCA-2",
                        document_id="DOC-RCA-2",
                        chunk_id="CHK-RCA-2",
                        sentence_id="SEN-2",
                        claim_hash="hash-clm-rca-2",
                        claim_text="Kenaikan harga pangan tidak selalu berkaitan dengan distribusi lokal.",
                        normalized_claim="kenaikan harga pangan tidak selalu berkaitan dengan distribusi lokal",
                        claim_type="descriptive",
                        modality="asserted",
                        polarity="negative",
                        algorithm_version="3e-v1",
                    ),
                    EvidenceRecord(
                        evidence_id="EVD-LOG",
                        document_id="DOC-RCA-1",
                        chunk_id="CHK-RCA-1",
                        quote_hash="hash-evd-log",
                        quote_text="Akses jalan desa yang rusak memperlambat distribusi beras di Kabupaten Tasikmalaya.",
                        page_number=4,
                        organization="BPS Daerah",
                        publication_date="2025-03-01",
                        methodology="Survey lapangan",
                        source_type="uploaded_document",
                    ),
                    EvidenceRecord(
                        evidence_id="EVD-DST",
                        document_id="DOC-RCA-1",
                        chunk_id="CHK-RCA-1",
                        quote_hash="hash-evd-dst",
                        quote_text="Gangguan distribusi pangan meningkatkan kerentanan pasokan desa.",
                        page_number=6,
                        organization="Dinas Ketahanan Pangan",
                        publication_date="2025-04-10",
                        methodology="Analisis rantai pasok",
                        source_type="uploaded_document",
                    ),
                    EvidenceRecord(
                        evidence_id="EVD-PRC",
                        document_id="DOC-RCA-2",
                        chunk_id="CHK-RCA-2",
                        quote_hash="hash-evd-prc",
                        quote_text="Studi independen menemukan fluktuasi harga lebih dipengaruhi pasar regional.",
                        page_number=11,
                        organization="Lembaga Riset Pangan",
                        publication_date="2025-02-15",
                        source_type="uploaded_document",
                    ),
                    EvidenceRecord(
                        evidence_id="EVD-VAL",
                        document_id="DOC-RCA-3",
                        chunk_id="CHK-RCA-3",
                        quote_hash="hash-evd-val",
                        quote_text="Degradasi lahan menurunkan produktivitas padi sebesar 18%.",
                        page_number=2,
                        organization="Balai Pertanian",
                        publication_date="2025-06-01",
                        methodology="Uji petak lahan",
                        source_type="uploaded_document",
                    ),
                    EvidenceRecord(
                        evidence_id="EVD-SYN",
                        document_id="DOC-RCA-SYN",
                        chunk_id="CHK-RCA-SYN",
                        quote_hash="hash-evd-syn",
                        quote_text="Bukti sintetis untuk pengujian pipeline.",
                        source_type="synthetic",
                    ),
                    ClaimEvidenceLinkRecord(
                        link_id="CEL-LOG",
                        claim_id="CLM-RCA-1",
                        evidence_id="EVD-LOG",
                        document_id="DOC-RCA-1",
                        chunk_id="CHK-RCA-1",
                        quote_text="Akses jalan desa yang rusak memperlambat distribusi beras di Kabupaten Tasikmalaya.",
                        relationship_type="supports",
                        explanation="Mendukung mekanisme logistik.",
                        evidence_start_offset=0,
                        evidence_end_offset=50,
                        algorithm_version="3e-v1",
                        validation_status="approved",
                    ),
                    ClaimEvidenceLinkRecord(
                        link_id="CEL-PRC-CON",
                        claim_id="CLM-RCA-2",
                        evidence_id="EVD-PRC",
                        document_id="DOC-RCA-2",
                        chunk_id="CHK-RCA-2",
                        quote_text="Studi independen menemukan fluktuasi harga lebih dipengaruhi pasar regional.",
                        relationship_type="contradicts",
                        explanation="Membantah bahwa kenaikan harga semata faktor lokal.",
                        evidence_start_offset=0,
                        evidence_end_offset=50,
                        algorithm_version="3e-v1",
                        validation_status="approved",
                    ),
                ]
            )
            db.commit()
        yield client

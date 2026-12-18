"""Tests for policy repository, structure/table extraction, and historical status resolution (Sprint 6A)."""

from datetime import date

from app.schemas.nlp.alignment import PolicyDocumentCreateRequest
from app.services.policy.policy_extractor import extract_policy_structure
from app.services.policy.policy_ingestion import register_policy_document
from app.services.policy.policy_status_resolver import resolve_policy_status


def test_policy_registration_and_structure_table_extraction(align_client):
    raw_text = (
        "[Page 1]\n"
        "Tujuan: Meningkatkan ketahanan pangan masyarakat pedesaan dan pendapatan petani kecil.\n"
        "Strategi: Penguatan infrastruktur logistik distribusi pangan.\n"
        "[Page 2]\n"
        "| Indikator | Target | Satuan |\n"
        "|---|---|---|\n"
        "| Indeks Ketahanan Pangan | 85 | poin |\n"
    )
    with align_client.app.state.db.session_factory() as db:
        doc = register_policy_document(
            db,
            PolicyDocumentCreateRequest(
                title="RPJMD Kabupaten Tasikmalaya 2022-2026",
                document_type="RPJMD",
                issuing_authority="Pemkab Tasikmalaya",
                jurisdiction="Kabupaten Tasikmalaya",
                policy_level="regency_municipal",
                domain="food_security",
                effective_date="2022-01-01",
                expiry_date="2026-12-31",
                raw_text=raw_text,
            ),
        )
        extracted = extract_policy_structure(db, doc.policy_id)
        assert extracted is not None
        assert extracted.extraction_status == "extracted"
        assert len(extracted.provisions) >= 3
        assert any(p.page_number == 2 and p.element_type == "table_row" for p in extracted.provisions)
        assert any("petani kecil" in pop.lower() for p in extracted.provisions for pop in p.target_populations)
        assert len(extracted.indicators) >= 1
        assert extracted.indicators[0].name == "Indeks Ketahanan Pangan"


def test_historical_policy_status_resolution(align_client):
    with align_client.app.state.db.session_factory() as db:
        old_doc = register_policy_document(
            db,
            PolicyDocumentCreateRequest(
                title="RPJMD Lama 2016-2021",
                document_type="RPJMD",
                issuing_authority="Pemkab Tasikmalaya",
                jurisdiction="Kabupaten Tasikmalaya",
                policy_level="regency_municipal",
                legal_status="expired",
                effective_date="2016-01-01",
                expiry_date="2021-12-31",
            ),
        )
        from app.repositories.policy_repository import PolicyRepository

        rec = PolicyRepository(db).get_document(old_doc.policy_id)
        assert rec is not None

        curr = resolve_policy_status(rec, period_start=date(2025, 1, 1), include_historical=False)
        assert curr.is_applicable is False

        hist = resolve_policy_status(rec, period_start=date(2025, 1, 1), include_historical=True)
        assert hist.is_applicable is True
        assert hist.resolved_status == "historical_expired"

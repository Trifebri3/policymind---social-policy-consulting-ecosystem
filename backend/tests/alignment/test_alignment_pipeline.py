"""Tests for alignment matching, 8-dimension assessment, conflicts, gaps, and evaluation (Sprint 6A)."""

from app.schemas.nlp.alignment import PolicyDocumentCreateRequest
from app.services.alignment.conflict_detector import detect_policy_conflicts_and_overlaps
from app.services.alignment.evaluation import evaluate_alignment_matching
from app.services.alignment.framework_retriever import RetrievedPolicyBundle
from app.services.policy.policy_extractor import extract_policy_structure
from app.services.policy.policy_ingestion import register_policy_document
from app.services.policy.policy_status_resolver import PolicyStatusResolution


def test_conflict_detector_flags_production_vs_water_restriction_tradeoff(align_client):
    with align_client.app.state.db.session_factory() as db:
        d1 = register_policy_document(
            db,
            PolicyDocumentCreateRequest(
                title="Kebijakan Peningkatan Produksi Pangan",
                document_type="Strategi Sektoral",
                issuing_authority="Kementan",
                jurisdiction="Indonesia",
                policy_level="national",
                domain="food_security",
                raw_text="Program: Meningkatkan produksi pertanian padi nasional.",
            ),
        )
        d2 = register_policy_document(
            db,
            PolicyDocumentCreateRequest(
                title="Regulasi Konservasi Sumber Daya Air",
                document_type="Peraturan Daerah",
                issuing_authority="Pemprov Jawa Barat",
                jurisdiction="Jawa Barat",
                policy_level="provincial",
                domain="environment",
                raw_text="Arahan: Pembatasan penggunaan air irigasi pada musim kemarau.",
            ),
        )
        e1 = extract_policy_structure(db, d1.policy_id)
        e2 = extract_policy_structure(db, d2.policy_id)
        assert e1 and e2

        from app.repositories.policy_repository import PolicyRepository

        repo = PolicyRepository(db)
        b1 = RetrievedPolicyBundle(
            document=repo.get_document(d1.policy_id),  # type: ignore[arg-type]
            status_resolution=PolicyStatusResolution(True, "active", "active"),
            provisions=e1.provisions,
        )
        b2 = RetrievedPolicyBundle(
            document=repo.get_document(d2.policy_id),  # type: ignore[arg-type]
            status_resolution=PolicyStatusResolution(True, "active", "active"),
            provisions=e2.provisions,
        )
        conflicts = detect_policy_conflicts_and_overlaps([b1, b2])
        assert len(conflicts) == 1
        assert conflicts[0].conflict_type == "potential_trade_off"


def test_evaluate_alignment_matching_metrics():
    res = evaluate_alignment_matching(
        expected_ids=["2.1", "2.3"],
        predicted_ids=["2.3", "2.1", "6.4"],
        k=2,
        y_cls_true=["direct_alignment", "indirect_alignment"],
        y_cls_pred=["direct_alignment", "indirect_alignment"],
        dataset_source_type="synthetic",
    )
    assert res["precision_at_k"] == 1.0
    assert res["recall_at_k"] == 1.0
    assert res["alignment_classification_macro_f1"] == 1.0
    assert res["evaluation_scope"] == "synthetic_pipeline_evaluation"

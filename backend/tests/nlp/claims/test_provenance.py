"""Tests for provenance validation and Sprint 3E gold evaluation metrics."""

from app.services.claim_extraction.evaluation import GoldClaimAnnotation, GoldClaimSample, evaluate_claims_on_gold
from app.services.evidence.provenance_validator import validate_evidence_offsets


def test_provenance_offset_validation():
    text = "Sekitar 1.200 hektare lahan mengalami kekeringan."
    assert validate_evidence_offsets(text, text, 0, len(text)) is True
    assert validate_evidence_offsets(text, "wrong quote", 0, 11) is False
    assert validate_evidence_offsets(text, text, -1, len(text)) is False


def test_gold_claim_evaluation_interface():
    from datetime import UTC, datetime
    from app.schemas.nlp.claim import ClaimSchema
    from app.schemas.nlp.evidence_link import ClaimEvidenceLinkSchema

    now = datetime.now(UTC)
    sample = GoldClaimSample(
        document_id="GOLD-CLM-1",
        text="Deforestasi menyebabkan banjir.",
        language="id",
        claims=[
            GoldClaimAnnotation(
                claim_text="Deforestasi menyebabkan banjir.",
                claim_type="causal",
                modality="asserted",
                polarity="positive",
                quote_text="Deforestasi menyebabkan banjir.",
                relationship_type="supports",
            )
        ],
        dataset_source_type="synthetic",
    )

    def _predict(s: GoldClaimSample):
        c = ClaimSchema(
            claim_id="CLM-1",
            document_id=s.document_id,
            chunk_id="CH-1",
            sentence_id="S-1",
            claim_text=s.text,
            normalized_claim=s.text,
            claim_type="causal",
            modality="asserted",
            polarity="positive",
            algorithm_version="test",
            created_at=now,
            updated_at=now,
        )
        lnk = ClaimEvidenceLinkSchema(
            link_id="LNK-1",
            claim_id="CLM-1",
            evidence_id="EVD-1",
            document_id=s.document_id,
            chunk_id="CH-1",
            quote_text=s.text,
            relationship_type="supports",
            explanation="exact",
            evidence_start_offset=0,
            evidence_end_offset=len(s.text),
            algorithm_version="test",
            created_at=now,
        )
        return [c], [lnk]

    report = evaluate_claims_on_gold([sample], _predict)
    assert report["claim_f1"] == 1.0
    assert report["claim_type_macro_f1"] == 1.0
    assert report["evidence_span_exact_match"] == 1.0
    assert report["provenance_completeness_rate"] == 1.0
    assert report["evaluation_scope"] == "synthetic_pipeline_evaluation"

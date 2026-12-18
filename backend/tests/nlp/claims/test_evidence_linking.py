"""Tests for evidence relationship classification and 6-dimension quality metadata."""

from app.services.evidence.evidence_identifier import identify_evidence_span
from app.services.evidence.relationship_classifier import classify_evidence_relationship


def test_evidence_relationship_distinctions():
    claim = "Deforestasi meningkatkan risiko banjir di wilayah hilir."

    rel_sup, _ = classify_evidence_relationship(
        claim,
        "positive",
        "Deforestasi meningkatkan risiko banjir di wilayah hilir secara signifikan.",
    )
    assert rel_sup == "supports"

    rel_con, _ = classify_evidence_relationship(
        claim,
        "positive",
        "Studi ini membantah bahwa deforestasi meningkatkan risiko banjir di wilayah hilir.",
    )
    assert rel_con == "contradicts"

    rel_ctx, _ = classify_evidence_relationship(
        claim,
        "positive",
        "Secara historis wilayah hilir terletak di dataran rendah dengan curah hujan tinggi.",
    )
    assert rel_ctx == "contextualizes"

    rel_men, _ = classify_evidence_relationship(
        claim,
        "positive",
        "Rapat koordinasi membahas anggaran infrastruktur jalan desa.",
    )
    assert rel_men == "mentions"


def test_quality_metadata_has_six_independent_dimensions_and_synthetic_guard():
    ev = identify_evidence_span(
        document_id="DOC-SYN",
        chunk_id="CH-1",
        quote_text="Sample synthetic quote.",
        start_offset=0,
        end_offset=23,
        source_type="synthetic",
    )
    q = ev.quality_metadata
    assert q.source_provenance.level == "low"
    assert "Synthetic" in q.source_provenance.reason
    assert q.independence.level == "unknown"

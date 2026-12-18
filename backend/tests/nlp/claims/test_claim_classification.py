"""Tests for claim type classification, modality, polarity, SPO, and scopes."""

from app.services.claim_extraction.attribute_extractor import extract_claim_attributes
from app.services.claim_extraction.claim_classifier import classify_claim_type


def test_claim_types_indonesian_and_english():
    assert classify_claim_type("Sekitar 1.200 hektare lahan mengalami kekeringan pada 2025.") == "statistical"
    assert classify_claim_type("Perubahan iklim menyebabkan penurunan produktivitas.") == "causal"
    assert classify_claim_type("Pemerintah daerah harus memperkuat irigasi petani kecil.") == "normative"
    assert classify_claim_type("Agricultural output will decline under severe drought.") == "predictive"
    assert classify_claim_type("According to the ministry report, rural poverty declined.") == "attribution"


def test_modality_negation_spo_and_scopes():
    text = "Pada 2025, perubahan iklim diduga menyebabkan penurunan produktivitas di Kabupaten Bandung."
    attrs = extract_claim_attributes(text, "DOC-3", "CH-1", language="id")
    assert attrs.modality == "suspected"  # 'diduga' never upgraded to asserted
    assert attrs.polarity == "positive"
    assert attrs.temporal_scope == "2025"
    assert attrs.geographic_scope == "Kabupaten Bandung"
    assert attrs.subject == "Perubahan Iklim"
    assert attrs.predicate == "MAY_CONTRIBUTE_TO"
    assert attrs.object == "Penurunan Produktivitas"
    assert "diduga" in attrs.qualifiers

    neg_attrs = extract_claim_attributes(
        "Perubahan iklim tidak menyebabkan gagal panen.",
        "DOC-3",
        "CH-2",
        language="id",
    )
    assert neg_attrs.polarity == "negative"

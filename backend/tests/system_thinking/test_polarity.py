"""Tests for polarity assessment with negation, modality, and association-only rules (Sprint 5B)."""

from app.services.system_thinking.polarity_assessor import assess_relationship_polarity


def test_positive_and_negative_polarity():
    pos = assess_relationship_polarity(
        mechanism_text="Peningkatan akses air meningkatkan produktivitas.",
        relationship_type="reported_causal_claim",
    )
    assert pos.polarity == "positive"

    neg = assess_relationship_polarity(
        mechanism_text="Peningkatan biaya produksi menurunkan keuntungan.",
        relationship_type="reported_causal_claim",
    )
    assert neg.polarity == "negative"


def test_negation_and_association_produce_unknown_polarity():
    negated = assess_relationship_polarity(
        mechanism_text="Program ini tidak menurunkan kemiskinan secara langsung.",
        relationship_type="reported_causal_claim",
    )
    assert negated.polarity == "unknown"

    assoc = assess_relationship_polarity(
        mechanism_text="Infrastruktur berkaitan dengan pertumbuhan ekonomi.",
        relationship_type="association_only",
    )
    assert assoc.polarity == "unknown"

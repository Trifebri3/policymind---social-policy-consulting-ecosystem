"""Tests for time-delay extraction without fabricating durations (Sprint 5B)."""

from app.services.system_thinking.delay_assessor import assess_delay


def test_known_estimated_and_unknown_delays():
    known = assess_delay(
        relationship_id="R1",
        text="Perubahan produktivitas terjadi setelah 3 bulan masa tanam.",
        source_id="EVD-1",
    )
    assert known.delay_status == "known"
    assert known.delay_value == 3.0
    assert known.delay_unit == "month"
    assert known.delay_source_id == "EVD-1"

    est = assess_delay(
        relationship_id="R2",
        text="Dampak diperkirakan muncul after 2 years.",
        source_id="EXPERT-1",
        is_expert_estimate=True,
    )
    assert est.delay_status == "estimated"
    assert est.delay_value == 2.0
    assert est.delay_unit == "year"

    unk = assess_delay(
        relationship_id="R3",
        text="Pendapatan petani mendorong investasi pertanian.",
        source_id=None,
    )
    assert unk.delay_status == "unknown"
    assert unk.delay_value is None
    assert unk.delay_unit is None

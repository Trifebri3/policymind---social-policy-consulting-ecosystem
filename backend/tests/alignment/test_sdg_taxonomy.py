"""Tests for versioned UN SDG taxonomy import and query (Sprint 6A)."""

import pytest

from app.services.sdg.framework_importer import (
    SDGImportError,
    get_official_un_sdg_sample_payload,
    import_sdg_framework,
)


def test_idempotent_import_and_version_preservation(align_client):
    with align_client.app.state.db.session_factory() as db:
        p1 = get_official_un_sdg_sample_payload("UN-SDG-2015-v1")
        fw1, created1 = import_sdg_framework(db, p1)
        assert created1 is True
        assert fw1.goal_count == 4

        # Idempotent re-import
        fw1_again, created_again = import_sdg_framework(db, p1)
        assert created_again is False
        assert fw1_again.framework_id == fw1.framework_id

        # Second version preserved alongside first
        p2 = get_official_un_sdg_sample_payload("UN-SDG-2023-v2")
        fw2, created2 = import_sdg_framework(db, p2)
        assert created2 is True
        assert fw2.framework_id != fw1.framework_id


def test_duplicate_target_code_raises_error(align_client):
    payload = get_official_un_sdg_sample_payload("UN-SDG-BAD")
    payload.goals[0].targets.append(payload.goals[0].targets[0].model_copy())
    with align_client.app.state.db.session_factory() as db:
        with pytest.raises(SDGImportError) as exc:
            import_sdg_framework(db, payload)
        assert exc.value.error_code == "DUPLICATE_TARGET_CODE"

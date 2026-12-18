"""Tests for the centralized relation taxonomy registry."""

import pytest

from app.nlp.relations import UnknownRelationTypeError, get_default_relation_registry


def test_relation_registry_has_core_types_and_compatibility():
    reg = get_default_relation_registry()
    for required in (
        "CAUSES",
        "MAY_CONTRIBUTE_TO",
        "ASSOCIATED_WITH",
        "AFFECTS",
        "EXACERBATES",
        "MITIGATES",
        "DEPENDS_ON",
        "IMPLEMENTED_BY",
        "TARGETS",
        "ALIGNED_WITH",
        "SUPPORTED_BY",
        "LOCATED_IN",
        "MAY_INCREASE",
        "MAY_REDUCE",
        "MAY_WORSEN",
    ):
        assert reg.is_valid(required)

    assert reg.is_compatible("CAUSES", "CAUSE", "IMPACT") is True
    assert reg.is_compatible("LOCATED_IN", "GOVERNMENT", "LOCATION") is True
    assert reg.is_compatible("LOCATED_IN", "CAUSE", "IMPACT") is False

    with pytest.raises(UnknownRelationTypeError):
        reg.validate("INVALID_REL")

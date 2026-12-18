"""Tests for the 14-category entity registry."""

import pytest

from app.nlp.ner import EntityRegistry, UnknownEntityTypeError, get_default_entity_registry
from app.schemas.nlp.entity import EntityTypeDefinition


def test_default_14_entity_types_without_duplicates():
    registry = get_default_entity_registry()
    expected = [
        "ISSUE",
        "CAUSE",
        "IMPACT",
        "ORGANIZATION",
        "GOVERNMENT",
        "LOCATION",
        "POLICY",
        "PROGRAM",
        "POPULATION_GROUP",
        "SDG",
        "INDICATOR",
        "INTERVENTION",
        "RESOURCE",
        "TIME_PERIOD",
    ]
    assert registry.type_names == expected
    assert len(set(registry.type_names)) == 14


def test_validate_unknown_entity_type_and_extension():
    registry = EntityRegistry()
    assert registry.validate("location") == "LOCATION"

    with pytest.raises(UnknownEntityTypeError):
        registry.validate("ALIEN_ARTIFACT")

    registry.register_type(
        EntityTypeDefinition(name="INFRASTRUCTURE", code="INF", description="Physical infrastructure.")
    )
    assert registry.validate("INFRASTRUCTURE") == "INFRASTRUCTURE"

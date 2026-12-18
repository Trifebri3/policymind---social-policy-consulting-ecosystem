"""Tests for the centralized issue classification label registry."""

import pytest

from app.nlp.classification.label_registry import (
    LabelRegistry,
    UnknownLabelError,
    get_default_label_registry,
)
from app.schemas.nlp.classification import LabelDefinition


def test_default_eight_domains_registered():
    registry = get_default_label_registry()
    expected = [
        "environment",
        "economy",
        "health",
        "education",
        "food_security",
        "governance",
        "climate",
        "social",
    ]
    assert registry.label_names == expected
    assert registry.get("environment").code == "ENV"
    assert registry.get("food_security").code == "FOD"


def test_validate_labels_and_reject_unknown():
    registry = get_default_label_registry()
    validated = registry.validate_labels(["Environment", "climate", "environment"])
    assert validated == ["environment", "climate"]

    with pytest.raises(UnknownLabelError) as exc_info:
        registry.validate_labels(["environment", "nonexistent_domain"])
    assert "nonexistent_domain" in exc_info.value.unknown_labels


def test_future_label_expansion():
    registry = LabelRegistry()
    registry.register_label(
        LabelDefinition(
            name="infrastructure",
            code="INF",
            description="Transport, energy, and digital connectivity infrastructure.",
        )
    )
    assert "infrastructure" in registry.label_names
    assert registry.validate_labels(["infrastructure", "economy"]) == ["infrastructure", "economy"]

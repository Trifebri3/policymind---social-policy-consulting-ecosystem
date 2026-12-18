"""Negation detection preventing negated statements from becoming positive causal edges."""

from dataclasses import dataclass
import re

from app.schemas.nlp.relation import NegationPolarity

_NEGATION_RE = re.compile(
    r"\b(?:tidak\s+menyebabkan|tidak\s+berkaitan\s+dengan|tidak\s+berdampak|tidak\s+meningkatkan|"
    r"tidak\s+mengurangi|bukan\s+merupakan\s+penyebab|tidak|bukan|"
    r"does\s+not|do\s+not|did\s+not|is\s+not|are\s+not|cannot|not\s+associated\s+with|no\s+evidence)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class NegationResult:
    """Detected negation flag, polarity, and exact trigger phrase."""

    negation: bool
    polarity: NegationPolarity
    trigger: str | None


def detect_negation(bridge_text: str, is_uncertain_modality: bool = False) -> NegationResult:
    """Detect negation triggers in the relation bridge span."""
    m = _NEGATION_RE.search(bridge_text)
    if m:
        return NegationResult(
            negation=True,
            polarity="negative",
            trigger=m.group(0),
        )
    if is_uncertain_modality:
        return NegationResult(
            negation=False,
            polarity="uncertain",
            trigger=None,
        )
    return NegationResult(
        negation=False,
        polarity="positive",
        trigger=None,
    )

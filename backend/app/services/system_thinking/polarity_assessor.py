"""Polarity assessment for qualitative causal relationships (positive, negative, unknown)."""

from dataclasses import dataclass
import re

from app.schemas.nlp.system_thinking import PolarityType, RelationshipEpistemicType

_POSITIVE_RE = re.compile(
    r"\b(?:meningkatkan|menambah|memperkuat|mendorong|mempercepat|memicu|berkontribusi\s+terhadap\s+peningkatan|"
    r"increases?|raises?|boosts?|strengthens?|accelerates?|improves?|drives?)\b",
    re.IGNORECASE,
)
_NEGATIVE_RE = re.compile(
    r"\b(?:menurunkan|mengurangi|melemahkan|menghambat|membatasi|memperburuk|menekan|mengganggu|"
    r"decreases?|reduces?|lowers?|weakens?|restricts?|limits?|hinders?|worsens?|mitigates?)\b",
    re.IGNORECASE,
)
_NEGATION_RE = re.compile(
    r"\b(?:tidak|bukan|belum|tanpa|gagal|does\s+not|do\s+not|is\s+not|not|never|no\s+longer)\b",
    re.IGNORECASE,
)
_ASSOC_ONLY_RE = re.compile(
    r"\b(?:berkaitan\s+dengan|berhubungan\s+dengan|associated\s+with|correlated\s+with|related\s+to)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class PolarityAssessmentResult:
    polarity: PolarityType
    rationale: str
    assessment_method: str = "rule_based"


def assess_relationship_polarity(
    *,
    mechanism_text: str,
    relationship_type: RelationshipEpistemicType,
    graph_relation_type: str | None = None,
) -> PolarityAssessmentResult:
    """Assess polarity (positive, negative, unknown) accounting for negation and association-only edges."""
    if relationship_type == "association_only" or graph_relation_type == "ASSOCIATED_WITH":
        return PolarityAssessmentResult(
            polarity="unknown",
            rationale="Association-only relationship; direction of change (polarity) is not established.",
        )

    if graph_relation_type == "MITIGATES":
        if _NEGATION_RE.search(mechanism_text):
            return PolarityAssessmentResult(
                polarity="unknown",
                rationale="Negated mitigation statement; polarity marked unknown pending expert review.",
            )
        return PolarityAssessmentResult(
            polarity="negative",
            rationale="MITIGATES relationship indicates target tends to decrease when source increases.",
        )

    text = (mechanism_text or "").strip()
    if not text:
        return PolarityAssessmentResult(
            polarity="unknown",
            rationale="No mechanism or evidence text available to determine polarity.",
        )

    if _NEGATION_RE.search(text):
        return PolarityAssessmentResult(
            polarity="unknown",
            rationale="Negation detected in mechanism text; polarity cannot be safely assigned as positive or negative.",
        )

    if _ASSOC_ONLY_RE.search(text) and not (_POSITIVE_RE.search(text) or _NEGATIVE_RE.search(text)):
        return PolarityAssessmentResult(
            polarity="unknown",
            rationale="Statement expresses association without directional change.",
        )

    has_pos = bool(_POSITIVE_RE.search(text))
    has_neg = bool(_NEGATIVE_RE.search(text))

    if has_pos and not has_neg:
        return PolarityAssessmentResult(
            polarity="positive",
            rationale="Directional cue indicates target changes in the same direction as source.",
        )
    if has_neg and not has_pos:
        return PolarityAssessmentResult(
            polarity="negative",
            rationale="Directional cue indicates target changes in the opposite direction to source.",
        )
    return PolarityAssessmentResult(
        polarity="unknown",
        rationale="Ambiguous or conflicting directional cues; polarity left unknown.",
    )

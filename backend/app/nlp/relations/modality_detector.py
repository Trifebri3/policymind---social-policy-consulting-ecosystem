"""Modality detection for tentative vs certain relation claims."""

from dataclasses import dataclass
import re

from app.schemas.nlp.relation import ModalityValue

_UNCERTAIN_RE = re.compile(
    r"\b(?:belum\s+pasti|diduga|unclear|uncertain|allegedly|speculated)\b",
    re.IGNORECASE,
)
_POSSIBLE_RE = re.compile(
    r"\b(?:dapat|bisa|mungkin|berpotensi|cenderung|may|might|could|potentially|possibly|likely)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ModalityResult:
    """Detected modality value and exact trigger expression."""

    modality: ModalityValue
    trigger: str | None


def detect_modality(bridge_text: str) -> ModalityResult:
    """Detect certainty/uncertainty modality markers in the relation context span."""
    m_unc = _UNCERTAIN_RE.search(bridge_text)
    if m_unc:
        return ModalityResult(modality="uncertain", trigger=m_unc.group(0))

    m_pos = _POSSIBLE_RE.search(bridge_text)
    if m_pos:
        return ModalityResult(modality="possible", trigger=m_pos.group(0))

    return ModalityResult(modality="certain", trigger=None)

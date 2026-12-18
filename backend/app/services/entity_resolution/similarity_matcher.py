"""Fuzzy string similarity matcher for entity resolution."""

from difflib import SequenceMatcher
import re

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def compute_string_similarity(a: str, b: str) -> float:
    """Compute non-probabilistic string similarity in [0.0, 1.0]."""
    a_low = a.lower().strip()
    b_low = b.lower().strip()
    seq = SequenceMatcher(None, a_low, b_low).ratio()
    ta = set(_TOKEN_RE.findall(a_low))
    tb = set(_TOKEN_RE.findall(b_low))
    jac = (len(ta & tb) / len(ta | tb)) if (ta and tb) else 0.0
    return round(max(seq, jac), 4)

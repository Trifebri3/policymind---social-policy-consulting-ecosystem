"""Candidate matching combining exact, alias, fuzzy string, and type/context checks."""

from dataclasses import dataclass

from app.db.models import EntityRecord
from app.services.entity_resolution.normalizer import normalize_for_resolution
from app.services.entity_resolution.similarity_matcher import compute_string_similarity


@dataclass(frozen=True)
class MatchedPair:
    source: EntityRecord
    target: EntityRecord
    canonical_name: str
    matching_method: str
    matching_score: float | None
    requires_human_approval: bool


def match_entity_candidates(
    source_entities: list[EntityRecord],
    all_entities: list[EntityRecord],
    fuzzy_threshold: float = 0.78,
    auto_approve_exact: bool = False,
) -> list[MatchedPair]:
    """Identify exact, alias, and fuzzy candidate matches across entity records."""
    pairs: list[MatchedPair] = []
    seen: set[tuple[str, str]] = set()

    for src in source_entities:
        src_key, src_canon = normalize_for_resolution(src.text, src.entity_type)
        for tgt in all_entities:
            if src.entity_id == tgt.entity_id:
                continue
            if src.entity_type != tgt.entity_type:
                continue

            ordered = tuple(sorted((src.entity_id, tgt.entity_id)))
            if ordered in seen:
                continue

            tgt_key, tgt_canon = normalize_for_resolution(tgt.text, tgt.entity_type)

            if src.text.strip().lower() == tgt.text.strip().lower():
                seen.add(ordered)
                pairs.append(
                    MatchedPair(
                        source=src,
                        target=tgt,
                        canonical_name=tgt_canon,
                        matching_method="exact",
                        matching_score=1.0,
                        requires_human_approval=not auto_approve_exact,
                    )
                )
            elif src_key == tgt_key:
                seen.add(ordered)
                pairs.append(
                    MatchedPair(
                        source=src,
                        target=tgt,
                        canonical_name=tgt_canon,
                        matching_method="alias",
                        matching_score=0.95,
                        requires_human_approval=True,
                    )
                )
            else:
                sim = compute_string_similarity(src_key, tgt_key)
                if sim >= fuzzy_threshold:
                    seen.add(ordered)
                    pairs.append(
                        MatchedPair(
                            source=src,
                            target=tgt,
                            canonical_name=tgt_canon,
                            matching_method="fuzzy_string",
                            matching_score=sim,
                            requires_human_approval=True,
                        )
                    )

    pairs.sort(key=lambda p: (p.matching_score or 0.0), reverse=True)
    return pairs

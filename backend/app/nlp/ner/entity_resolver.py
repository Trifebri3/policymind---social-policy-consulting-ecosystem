"""Candidate-based entity resolution across documents without unsafe auto-merging."""

from difflib import SequenceMatcher
import re

from app.schemas.nlp.entity import EntityRecordSchema, ResolutionCandidate

_AMBIGUOUS_GUARDED_TYPES = {"ORGANIZATION", "GOVERNMENT", "POLICY", "PROGRAM", "LOCATION"}
_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _token_jaccard(a: str, b: str) -> float:
    ta = set(_TOKEN_RE.findall(a.lower()))
    tb = set(_TOKEN_RE.findall(b.lower()))
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def find_resolution_candidates(
    new_entities: list[EntityRecordSchema],
    existing_entities: list[EntityRecordSchema],
    similarity_threshold: float = 0.78,
) -> list[ResolutionCandidate]:
    """Identify exact, alias, and fuzzy-ambiguous candidate matches across entities.

    Ambiguous organizations, programs, policies, governments, and locations are never
    auto-merged; they are returned with requires_human_approval=True.
    """
    candidates: list[ResolutionCandidate] = []
    seen_pairs: set[tuple[str, str]] = set()

    for new_ent in new_entities:
        new_norm = new_ent.normalized_name.lower()
        for ext_ent in existing_entities:
            if new_ent.entity_id == ext_ent.entity_id:
                continue
            if new_ent.entity_type != ext_ent.entity_type:
                continue

            pair_key = (new_ent.entity_id, ext_ent.entity_id)
            if pair_key in seen_pairs:
                continue

            ext_norm = ext_ent.normalized_name.lower()
            if new_norm == ext_norm:
                if new_ent.text.lower() == ext_ent.text.lower():
                    match_type = "exact"
                    score = 1.0
                    needs_approval = False
                else:
                    match_type = "alias"
                    score = 0.95
                    needs_approval = new_ent.entity_type in _AMBIGUOUS_GUARDED_TYPES

                seen_pairs.add(pair_key)
                candidates.append(
                    ResolutionCandidate(
                        source_entity_id=new_ent.entity_id,
                        target_entity_id=ext_ent.entity_id,
                        source_text=new_ent.text,
                        target_text=ext_ent.text,
                        canonical_name=ext_ent.normalized_name,
                        entity_type=new_ent.entity_type,
                        match_type=match_type,
                        similarity_score=score,
                        requires_human_approval=needs_approval,
                    )
                )
                continue

            seq_sim = SequenceMatcher(None, new_norm, ext_norm).ratio()
            jac_sim = _token_jaccard(new_norm, ext_norm)
            combined_sim = round(max(seq_sim, jac_sim), 4)
            if combined_sim >= similarity_threshold:
                seen_pairs.add(pair_key)
                candidates.append(
                    ResolutionCandidate(
                        source_entity_id=new_ent.entity_id,
                        target_entity_id=ext_ent.entity_id,
                        source_text=new_ent.text,
                        target_text=ext_ent.text,
                        canonical_name=ext_ent.normalized_name,
                        entity_type=new_ent.entity_type,
                        match_type="fuzzy_ambiguous",
                        similarity_score=combined_sim,
                        requires_human_approval=True,
                    )
                )

    return candidates

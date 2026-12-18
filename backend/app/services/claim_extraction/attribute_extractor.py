"""Claim attribute extractor reusing Sprint 3C NER and Sprint 3D Relation Extraction."""

from dataclasses import dataclass
import re

from app.nlp.ner import EntityExtractor
from app.nlp.relations import (
    RuleBasedRelationExtractor,
    detect_negation,
    generate_candidate_pairs,
    get_default_relation_registry,
)
from app.schemas.nlp.claim import ClaimModality, ClaimPolarity

_SUSPECTED_RE = re.compile(r"\b(?:diduga|disinyalir|suspected|allegedly|speculated)\b", re.IGNORECASE)
_CONDITIONAL_RE = re.compile(r"\b(?:jika|apabila|bila|asalkan|if|provided\s+that|unless)\b", re.IGNORECASE)
_PROBABLE_RE = re.compile(r"\b(?:kemungkinan\s+besar|cenderung|likely|probably)\b", re.IGNORECASE)
_POSSIBLE_RE = re.compile(r"\b(?:dapat|bisa|mungkin|berpotensi|may|might|could|potentially|possibly)\b", re.IGNORECASE)
_QUALIFIER_RE = re.compile(
    r"\b(?:sekitar|kurang\s+lebih|hampir|diduga|berpotensi|dapat|mungkin|jika|apabila|"
    r"approximately|about|nearly|suspected|potentially|may|might|could|if)\b",
    re.IGNORECASE,
)


@dataclass
class ClaimAttributes:
    """Extracted structured attributes for an atomic claim."""

    subject: str | None
    predicate: str | None
    object: str | None
    modality: ClaimModality
    polarity: ClaimPolarity
    temporal_scope: str | None
    geographic_scope: str | None
    qualifiers: list[str]
    entity_refs: list[str]


def detect_claim_modality(text: str) -> ClaimModality:
    """Detect claim modality without upgrading uncertain or conditional claims to asserted."""
    if _SUSPECTED_RE.search(text):
        return "suspected"
    if _CONDITIONAL_RE.search(text):
        return "conditional"
    if _PROBABLE_RE.search(text):
        return "probable"
    if _POSSIBLE_RE.search(text):
        return "possible"
    return "asserted"


def extract_claim_attributes(
    claim_text: str,
    document_id: str,
    chunk_id: str,
    language: str,
    entity_extractor: EntityExtractor | None = None,
) -> ClaimAttributes:
    """Extract SPO (when reliable), modality, polarity, temporal/geographic scope, and entity refs."""
    ent_ext = entity_extractor or EntityExtractor()
    ner_res = ent_ext.extract(
        text=claim_text,
        document_id=document_id,
        chunk_id=chunk_id,
        language=language,
    )
    entities = ner_res.entities
    entity_refs = [e.entity_id for e in entities]

    temporal = [e.normalized_name for e in entities if e.entity_type == "TIME_PERIOD"]
    geographic = [e.normalized_name for e in entities if e.entity_type == "LOCATION"]
    temporal_scope = "; ".join(dict.fromkeys(temporal)) if temporal else None
    geographic_scope = "; ".join(dict.fromkeys(geographic)) if geographic else None

    modality = detect_claim_modality(claim_text)
    neg_res = detect_negation(claim_text, is_uncertain_modality=(modality in {"suspected", "possible"}))
    if neg_res.negation:
        polarity: ClaimPolarity = "negative"
    elif modality in {"suspected", "conditional"}:
        polarity = "positive" if not neg_res.negation else "negative"
    else:
        polarity = "positive"

    qualifiers = list(dict.fromkeys(m.group(0).lower() for m in _QUALIFIER_RE.finditer(claim_text)))

    # Attempt SPO via Sprint 3D relation extractor; never force incomplete triples
    subject: str | None = None
    predicate: str | None = None
    obj: str | None = None

    if len(entities) >= 2:
        reg = get_default_relation_registry()
        cands = generate_candidate_pairs(claim_text, entities, reg, chunk_id=chunk_id, max_candidates=10)
        rel_ext = RuleBasedRelationExtractor()
        for c in cands:
            matches = rel_ext.extract_for_candidate(claim_text, c, language=language)
            if matches:
                m = matches[0]
                subject = m.candidate.subject.normalized_name
                predicate = m.predicate
                obj = m.candidate.object.normalized_name
                break

    return ClaimAttributes(
        subject=subject,
        predicate=predicate,
        object=obj,
        modality=modality,
        polarity=polarity,
        temporal_scope=temporal_scope,
        geographic_scope=geographic_scope,
        qualifiers=qualifiers,
        entity_refs=entity_refs,
    )

"""Versioned bilingual relation trigger patterns for rule-based extraction."""

from dataclasses import dataclass
import re

RELATION_PATTERN_VERSION = "2026.01"


@dataclass(frozen=True)
class RelationPatternRule:
    """Trigger pattern mapping syntactic cues to a canonical predicate."""

    rule_id: str
    predicate: str
    pattern: re.Pattern[str]
    language: str
    # If True, the syntactic left entity in text is the semantic object and right entity is semantic subject
    # (e.g., "Pemerintah [ORG] melaksanakan Program [PRG]" -> Program IMPLEMENTED_BY Pemerintah)
    expect_reverse_order: bool = False


RELATION_PATTERN_RULES: tuple[RelationPatternRule, ...] = (
    # CAUSES / MAY_CONTRIBUTE_TO
    RelationPatternRule(
        rule_id="REL-CAU-ID-01",
        predicate="CAUSES",
        pattern=re.compile(r"\b(?:menyebabkan|mengakibatkan|memicu|menimbulkan)\b", re.IGNORECASE),
        language="id",
    ),
    RelationPatternRule(
        rule_id="REL-CAU-ID-02",
        predicate="MAY_CONTRIBUTE_TO",
        pattern=re.compile(r"\b(?:berkontribusi\s+terhadap|mendorong\s+terjadinya)\b", re.IGNORECASE),
        language="id",
    ),
    RelationPatternRule(
        rule_id="REL-CAU-EN-01",
        predicate="CAUSES",
        pattern=re.compile(r"\b(?:causes?|leads?\s+to|triggers?|results?\s+in)\b", re.IGNORECASE),
        language="en",
    ),
    RelationPatternRule(
        rule_id="REL-CAU-EN-02",
        predicate="MAY_CONTRIBUTE_TO",
        pattern=re.compile(r"\b(?:contributes?\s+to)\b", re.IGNORECASE),
        language="en",
    ),
    # MAY_INCREASE / MAY_REDUCE / MAY_WORSEN / EXACERBATES / MITIGATES
    RelationPatternRule(
        rule_id="REL-INC-ID-01",
        predicate="MAY_INCREASE",
        pattern=re.compile(r"\b(?:meningkatkan|menaikkan)\b", re.IGNORECASE),
        language="id",
    ),
    RelationPatternRule(
        rule_id="REL-INC-EN-01",
        predicate="MAY_INCREASE",
        pattern=re.compile(r"\b(?:increases?|raises?|boosts?)\b", re.IGNORECASE),
        language="en",
    ),
    RelationPatternRule(
        rule_id="REL-RED-ID-01",
        predicate="MAY_REDUCE",
        pattern=re.compile(r"\b(?:menurunkan)\b", re.IGNORECASE),
        language="id",
    ),
    RelationPatternRule(
        rule_id="REL-RED-EN-01",
        predicate="MAY_REDUCE",
        pattern=re.compile(r"\b(?:reduces?|decreases?|lowers?)\b", re.IGNORECASE),
        language="en",
    ),
    RelationPatternRule(
        rule_id="REL-EXA-ID-01",
        predicate="EXACERBATES",
        pattern=re.compile(r"\b(?:memperburuk|memperparah)\b", re.IGNORECASE),
        language="id",
    ),
    RelationPatternRule(
        rule_id="REL-EXA-EN-01",
        predicate="EXACERBATES",
        pattern=re.compile(r"\b(?:exacerbates?|worsens?|intensifies?)\b", re.IGNORECASE),
        language="en",
    ),
    RelationPatternRule(
        rule_id="REL-MIT-ID-01",
        predicate="MITIGATES",
        pattern=re.compile(r"\b(?:mengurangi|memitigasi|menekan|mengatasi)\b", re.IGNORECASE),
        language="id",
    ),
    RelationPatternRule(
        rule_id="REL-MIT-EN-01",
        predicate="MITIGATES",
        pattern=re.compile(r"\b(?:mitigates?|alleviates?|addresses?)\b", re.IGNORECASE),
        language="en",
    ),
    # ASSOCIATED_WITH
    RelationPatternRule(
        rule_id="REL-ASC-ID-01",
        predicate="ASSOCIATED_WITH",
        pattern=re.compile(r"\b(?:berkaitan\s+dengan|berhubungan\s+dengan|terkait\s+dengan)\b", re.IGNORECASE),
        language="id",
    ),
    RelationPatternRule(
        rule_id="REL-ASC-EN-01",
        predicate="ASSOCIATED_WITH",
        pattern=re.compile(r"\b(?:associated\s+with|correlated\s+with|linked\s+to|related\s+to)\b", re.IGNORECASE),
        language="en",
    ),
    # AFFECTS
    RelationPatternRule(
        rule_id="REL-AFF-ID-01",
        predicate="AFFECTS",
        pattern=re.compile(r"\b(?:berdampak\s+(?:pada|terhadap)|memengaruhi|mempengaruhi)\b", re.IGNORECASE),
        language="id",
    ),
    RelationPatternRule(
        rule_id="REL-AFF-EN-01",
        predicate="AFFECTS",
        pattern=re.compile(r"\b(?:affects?|impacts?|influences?)\b", re.IGNORECASE),
        language="en",
    ),
    # DEPENDS_ON
    RelationPatternRule(
        rule_id="REL-DEP-ID-01",
        predicate="DEPENDS_ON",
        pattern=re.compile(r"\b(?:bergantung\s+pada|tergantung\s+pada|membutuhkan)\b", re.IGNORECASE),
        language="id",
    ),
    RelationPatternRule(
        rule_id="REL-DEP-EN-01",
        predicate="DEPENDS_ON",
        pattern=re.compile(r"\b(?:depends?\s+on|relies?\s+on|requires?)\b", re.IGNORECASE),
        language="en",
    ),
    # IMPLEMENTED_BY (passive forward and active reverse)
    RelationPatternRule(
        rule_id="REL-IMP-ID-01",
        predicate="IMPLEMENTED_BY",
        pattern=re.compile(r"\b(?:dilaksanakan\s+oleh|dijalankan\s+oleh|diterapkan\s+oleh)\b", re.IGNORECASE),
        language="id",
        expect_reverse_order=False,
    ),
    RelationPatternRule(
        rule_id="REL-IMP-ID-02",
        predicate="IMPLEMENTED_BY",
        pattern=re.compile(r"\b(?:melaksanakan|menjalankan|menerapkan)\b", re.IGNORECASE),
        language="id",
        expect_reverse_order=True,
    ),
    RelationPatternRule(
        rule_id="REL-IMP-EN-01",
        predicate="IMPLEMENTED_BY",
        pattern=re.compile(r"\b(?:implemented\s+by|executed\s+by)\b", re.IGNORECASE),
        language="en",
        expect_reverse_order=False,
    ),
    RelationPatternRule(
        rule_id="REL-IMP-EN-02",
        predicate="IMPLEMENTED_BY",
        pattern=re.compile(r"\b(?:implements?|executes?)\b", re.IGNORECASE),
        language="en",
        expect_reverse_order=True,
    ),
    # TARGETS
    RelationPatternRule(
        rule_id="REL-TGT-ID-01",
        predicate="TARGETS",
        pattern=re.compile(r"\b(?:menargetkan|ditujukan\s+(?:untuk|bagi)|melindungi)\b", re.IGNORECASE),
        language="id",
    ),
    RelationPatternRule(
        rule_id="REL-TGT-EN-01",
        predicate="TARGETS",
        pattern=re.compile(r"\b(?:targets?|aimed\s+at|protects?)\b", re.IGNORECASE),
        language="en",
    ),
    # ALIGNED_WITH
    RelationPatternRule(
        rule_id="REL-ALN-ID-01",
        predicate="ALIGNED_WITH",
        pattern=re.compile(r"\b(?:selaras\s+dengan|mendukung\s+pencapaian)\b", re.IGNORECASE),
        language="id",
    ),
    RelationPatternRule(
        rule_id="REL-ALN-EN-01",
        predicate="ALIGNED_WITH",
        pattern=re.compile(r"\b(?:aligned\s+with|under)\b", re.IGNORECASE),
        language="en",
    ),
    # SUPPORTED_BY
    RelationPatternRule(
        rule_id="REL-SUP-ID-01",
        predicate="SUPPORTED_BY",
        pattern=re.compile(r"\b(?:didukung\s+oleh|dengan\s+anggaran)\b", re.IGNORECASE),
        language="id",
    ),
    RelationPatternRule(
        rule_id="REL-SUP-EN-01",
        predicate="SUPPORTED_BY",
        pattern=re.compile(r"\b(?:supported\s+by|funded\s+by)\b", re.IGNORECASE),
        language="en",
    ),
    # LOCATED_IN
    RelationPatternRule(
        rule_id="REL-LOC-ID-01",
        predicate="LOCATED_IN",
        pattern=re.compile(r"\b(?:berlokasi\s+di|terletak\s+di|berada\s+di|di)\b", re.IGNORECASE),
        language="id",
    ),
    RelationPatternRule(
        rule_id="REL-LOC-EN-01",
        predicate="LOCATED_IN",
        pattern=re.compile(r"\b(?:located\s+in|in)\b", re.IGNORECASE),
        language="en",
    ),
)

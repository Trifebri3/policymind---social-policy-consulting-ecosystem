"""Versioned bilingual dictionaries, regex rules, and alias mappings for rule-based NER."""

from dataclasses import dataclass
import re

ENTITY_DICTIONARY_VERSION = "2026.01"


@dataclass(frozen=True)
class PatternRule:
    """Deterministic regex pattern mapped to an entity type."""

    rule_id: str
    entity_type: str
    pattern: re.Pattern[str]
    description: str


@dataclass(frozen=True)
class DictionaryEntry:
    """Curated term mapped to an entity type and canonical name."""

    term: str
    entity_type: str
    canonical_name: str
    language: str = "both"


# Curated regex rules for structured development entities (no arbitrary capitalized-phrase guessing)
PATTERN_RULES: tuple[PatternRule, ...] = (
    PatternRule(
        rule_id="RULE-SDG-01",
        entity_type="SDG",
        pattern=re.compile(r"\b(?:SDG|TPB|Sustainable Development Goals?)\s*(?:No\.?\s*)?\d{1,2}\b", re.IGNORECASE),
        description="Matches SDG / TPB goal identifiers (e.g., SDG 2, TPB 13).",
    ),
    PatternRule(
        rule_id="RULE-TMP-01",
        entity_type="TIME_PERIOD",
        pattern=re.compile(
            r"\b(?:tahun\s+anggaran\s+\d{4}|TA\s+\d{4}|(?:Q[1-4]|Kuartal\s+(?:I{1,3}|IV|[1-4]))\s+\d{4}|\d{4}\s*[–\-]\s*\d{4}|(?:19|20)\d{2})\b",
            re.IGNORECASE,
        ),
        description="Matches years, year ranges (2024-2030), fiscal years, and quarters.",
    ),
    PatternRule(
        rule_id="RULE-GOV-01",
        entity_type="GOVERNMENT",
        pattern=re.compile(
            r"\b(?:Pemerintah\s+(?:Kabupaten|Kota|Provinsi|Daerah)\s+[A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+)?|"
            r"Pem(?:kab|kot|da)\s+(?:Kabupaten\s+|Kota\s+)?[A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+)?|"
            r"Kementerian\s+[A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+){0,2}|"
            r"Ministry\s+of\s+[A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+){0,1})\b"
        ),
        description="Matches Indonesian and English government institution names.",
    ),
    PatternRule(
        rule_id="RULE-LOC-01",
        entity_type="LOCATION",
        pattern=re.compile(
            r"\b(?:Kabupaten|Kota|Provinsi|Kecamatan|Desa|Kelurahan|District|Province)\s+[A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+)?\b"
        ),
        description="Matches administrative geographic units (Kabupaten, Kecamatan, District, etc.).",
    ),
    PatternRule(
        rule_id="RULE-POL-01",
        entity_type="POLICY",
        pattern=re.compile(
            r"\b(?:Undang-Undang|UU|Peraturan\s+Pemerintah|PP|Perpres|Perda)\s+(?:Nomor|No\.?)\s*\d+(?:\s+Tahun\s+\d{4})?\b",
            re.IGNORECASE,
        ),
        description="Matches formal Indonesian legal/policy instruments.",
    ),
    PatternRule(
        rule_id="RULE-PRG-01",
        entity_type="PROGRAM",
        pattern=re.compile(
            r"\b(?:Program\s+[A-Za-z]+(?:\s+[A-Za-z]+){1,4}|Rencana\s+Aksi\s+[A-Za-z]+(?:\s+[A-Za-z]+){1,3})\b",
            re.IGNORECASE,
        ),
        description="Matches explicit 'Program ...' and 'Rencana Aksi ...' phrases.",
    ),
    PatternRule(
        rule_id="RULE-RES-01",
        entity_type="RESOURCE",
        pattern=re.compile(
            r"\b(?:Rp\.?\s*\d+(?:[.,]\d+)?\s*(?:miliar|triliun|juta)?|APBN|APBD|dana\s+desa|anggaran\s+pembangunan)\b",
            re.IGNORECASE,
        ),
        description="Matches budget/financial resource mentions.",
    ),
)


CURATED_DICTIONARY: tuple[DictionaryEntry, ...] = (
    # GOVERNMENT
    DictionaryEntry("Bappenas", "GOVERNMENT", "Kementerian PPN/Bappenas", "id"),
    DictionaryEntry("Pemerintah daerah", "GOVERNMENT", "Pemerintah Daerah", "id"),
    DictionaryEntry("Regional government", "GOVERNMENT", "Regional Government", "en"),
    # ORGANIZATION
    DictionaryEntry("kelompok tani", "ORGANIZATION", "Kelompok Tani", "id"),
    DictionaryEntry("World Bank", "ORGANIZATION", "World Bank", "en"),
    DictionaryEntry("Bank Dunia", "ORGANIZATION", "World Bank", "id"),
    DictionaryEntry("UNDP", "ORGANIZATION", "UNDP", "both"),
    DictionaryEntry("FAO", "ORGANIZATION", "FAO", "both"),
    DictionaryEntry("WHO", "ORGANIZATION", "WHO", "both"),
    # LOCATION
    DictionaryEntry("Jawa Barat", "LOCATION", "Provinsi Jawa Barat", "id"),
    DictionaryEntry("Indonesia", "LOCATION", "Indonesia", "both"),
    # ISSUE
    DictionaryEntry("ketahanan pangan", "ISSUE", "Ketahanan Pangan", "id"),
    DictionaryEntry("food security", "ISSUE", "Food Security", "en"),
    DictionaryEntry("kemiskinan pedesaan", "ISSUE", "Kemiskinan Pedesaan", "id"),
    DictionaryEntry("rural poverty", "ISSUE", "Rural Poverty", "en"),
    DictionaryEntry("kerentanan ekonomi", "ISSUE", "Kerentanan Ekonomi", "id"),
    DictionaryEntry("economic vulnerability", "ISSUE", "Economic Vulnerability", "en"),
    DictionaryEntry("stunting", "ISSUE", "Stunting", "both"),
    # CAUSE
    DictionaryEntry("degradasi lahan", "CAUSE", "Degradasi Lahan", "id"),
    DictionaryEntry("land degradation", "CAUSE", "Land Degradation", "en"),
    DictionaryEntry("perubahan iklim", "CAUSE", "Perubahan Iklim", "id"),
    DictionaryEntry("climate change", "CAUSE", "Climate Change", "en"),
    DictionaryEntry("kekeringan", "CAUSE", "Kekeringan", "id"),
    # IMPACT
    DictionaryEntry("penurunan produktivitas", "IMPACT", "Penurunan Produktivitas", "id"),
    DictionaryEntry("gagal panen", "IMPACT", "Gagal Panen", "id"),
    DictionaryEntry("crop losses", "IMPACT", "Crop Losses", "en"),
    # INDICATOR
    DictionaryEntry("tingkat kemiskinan", "INDICATOR", "Tingkat Kemiskinan", "id"),
    DictionaryEntry("poverty rate", "INDICATOR", "Poverty Rate", "en"),
    DictionaryEntry("prevalensi stunting", "INDICATOR", "Prevalensi Stunting", "id"),
    DictionaryEntry("stunting prevalence", "INDICATOR", "Stunting Prevalence", "en"),
    DictionaryEntry("indeks pembangunan manusia", "INDICATOR", "Indeks Pembangunan Manusia", "id"),
    # POLICY
    DictionaryEntry("kebijakan pangan", "POLICY", "Kebijakan Pangan", "id"),
    DictionaryEntry("Climate Adaptation Strategy", "POLICY", "Climate Adaptation Strategy", "en"),
    # INTERVENTION
    DictionaryEntry("rehabilitasi lahan", "INTERVENTION", "Rehabilitasi Lahan", "id"),
    DictionaryEntry("irrigation rehabilitation", "INTERVENTION", "Irrigation Rehabilitation", "en"),
    DictionaryEntry("pelatihan vokasi", "INTERVENTION", "Pelatihan Vokasi", "id"),
    # POPULATION_GROUP
    DictionaryEntry("petani kecil", "POPULATION_GROUP", "Petani Kecil", "id"),
    DictionaryEntry("smallholder farmers", "POPULATION_GROUP", "Smallholder Farmers", "en"),
    DictionaryEntry("masyarakat pedesaan", "POPULATION_GROUP", "Masyarakat Pedesaan", "id"),
    DictionaryEntry("masyarakat", "POPULATION_GROUP", "Masyarakat", "id"),
    DictionaryEntry("kelompok rentan", "POPULATION_GROUP", "Kelompok Rentan", "id"),
    DictionaryEntry("vulnerable groups", "POPULATION_GROUP", "Vulnerable Groups", "en"),
)


# Versioned alias mapping for deterministic entity normalization
ENTITY_ALIAS_MAP: dict[str, tuple[str, str]] = {
    "pemkab bandung": ("Pemerintah Kabupaten Bandung", "GOVERNMENT"),
    "pemda kabupaten bandung": ("Pemerintah Kabupaten Bandung", "GOVERNMENT"),
    "pemerintah kabupaten bandung": ("Pemerintah Kabupaten Bandung", "GOVERNMENT"),
    "pemkot bogor": ("Pemerintah Kota Bogor", "GOVERNMENT"),
    "pemerintah kota bogor": ("Pemerintah Kota Bogor", "GOVERNMENT"),
    "bappenas": ("Kementerian PPN/Bappenas", "GOVERNMENT"),
    "bank dunia": ("World Bank", "ORGANIZATION"),
    "world bank": ("World Bank", "ORGANIZATION"),
    "jabar": ("Provinsi Jawa Barat", "LOCATION"),
    "jawa barat": ("Provinsi Jawa Barat", "LOCATION"),
    "ipm": ("Indeks Pembangunan Manusia", "INDICATOR"),
}

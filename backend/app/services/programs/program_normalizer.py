"""Program metadata normalization for names, organizations, locations, categories, and currency."""

import re
import unicodedata

PROGRAM_CATEGORIES: list[dict[str, str]] = [
    {"code": "government_program", "label": "Government Program", "description": "Ministry or regional government program"},
    {"code": "community_development", "label": "Community Development", "description": "Community empowerment and local capacity"},
    {"code": "environmental_program", "label": "Environmental Program", "description": "Environmental rehabilitation and conservation"},
    {"code": "education_program", "label": "Education Program", "description": "Education quality and access"},
    {"code": "health_program", "label": "Health Program", "description": "Public health and nutrition services"},
    {"code": "economic_empowerment", "label": "Economic Empowerment", "description": "Livelihoods, MSMEs, and income"},
    {"code": "infrastructure_program", "label": "Infrastructure Program", "description": "Physical and logistics infrastructure"},
    {"code": "research_innovation", "label": "Research & Innovation", "description": "Applied research and technology adoption"},
    {"code": "humanitarian_program", "label": "Humanitarian Program", "description": "Disaster response and humanitarian aid"},
    {"code": "climate_program", "label": "Climate Program", "description": "Climate adaptation and mitigation"},
]


def normalize_program_name(name: str) -> str:
    clean = unicodedata.normalize("NFKC", name).strip().lower()
    return re.sub(r"\s+", " ", clean)


def normalize_organization_name(org: str) -> str:
    s = unicodedata.normalize("NFKC", org).strip()
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"^Pemkab\b", "Pemerintah Kabupaten", s, flags=re.IGNORECASE)
    s = re.sub(r"^Pemkot\b", "Pemerintah Kota", s, flags=re.IGNORECASE)
    s = re.sub(r"^Pemprov\b", "Pemerintah Provinsi", s, flags=re.IGNORECASE)
    s = re.sub(r"^Kementan\b", "Kementerian Pertanian", s, flags=re.IGNORECASE)
    return s


def normalize_location_name(loc: str) -> str:
    s = unicodedata.normalize("NFKC", loc).strip()
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"^Kab\.\s*", "Kabupaten ", s, flags=re.IGNORECASE)
    return s


def normalize_currency(currency: str | None) -> str:
    if not currency:
        return "IDR"
    c = currency.strip().upper()
    return "IDR" if c in {"RP", "RUPIAH", "IDR"} else c

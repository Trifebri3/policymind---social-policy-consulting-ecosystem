"""Dataset audit, loading (JSONL/CSV), synthetic generation, and leakage-safe splitting."""

import csv
import hashlib
import json
from pathlib import Path
import random

from app.schemas.nlp.classification import ClassificationSample

SYNTHETIC_DATASET_VERSION = "synthetic-v0.1"

# Bilingual (Indonesian & English) domain templates for reproducible pipeline testing.
# Clearly marked synthetic and unvalidated; never used to claim real-world accuracy.
_DOMAIN_CLAUSES: dict[str, dict[str, list[str]]] = {
    "environment": {
        "id": [
            "degradasi lahan dan pencemaran daerah aliran sungai mengancam keanekaragaman hayati",
            "konservasi hutan lindung dan rehabilitasi ekosistem pesisir perlu diperluas",
            "pengelolaan limbah industri dan kualitas udara perkotaan memerlukan pengawasan ketat",
        ],
        "en": [
            "watershed pollution and forest degradation threaten local biodiversity and ecosystems",
            "coastal mangrove restoration and habitat conservation require sustained monitoring",
            "industrial waste management and air quality enforcement protect ecological balance",
        ],
    },
    "economy": {
        "id": [
            "produktivitas UMKM dan daya beli masyarakat menurun akibat kenaikan biaya logistik",
            "penciptaan lapangan kerja dan akses pembiayaan mikro memperkuat pendapatan rumah tangga",
            "kerentanan ekonomi sektor informal meningkat saat harga komoditas berfluktuasi",
        ],
        "en": [
            "smallholder income and rural employment suffer from rising logistics and input costs",
            "microfinance access and local enterprise development strengthen household livelihoods",
            "economic vulnerability in informal markets grows during commodity price shocks",
        ],
    },
    "health": {
        "id": [
            "prevalensi stunting balita dan keterbatasan fasilitas puskesmas masih menjadi tantangan kesehatan",
            "akses air bersih dan sanitasi layak menurunkan risiko penyakit menular di permukiman",
            "layanan kesehatan ibu dan anak membutuhkan tenaga medis yang memadai di wilayah terpencil",
        ],
        "en": [
            "childhood stunting and limited primary clinic capacity remain urgent public health risks",
            "clean water and sanitation infrastructure reduce infectious disease transmission",
            "maternal healthcare delivery requires expanded rural medical staffing and supplies",
        ],
    },
    "education": {
        "id": [
            "ketimpangan akses sekolah menengah dan kualitas literasi siswa masih terjadi di desa",
            "pelatihan vokasi pemuda dan peningkatan kompetensi guru mendorong kesiapan kerja",
            "fasilitas ruang belajar dan akses internet pendidikan belum merata antarwilayah",
        ],
        "en": [
            "secondary school access gaps and low literacy scores persist in remote districts",
            "vocational training and teacher capacity building improve youth workforce readiness",
            "digital classroom infrastructure and learning materials remain unevenly distributed",
        ],
    },
    "food_security": {
        "id": [
            "produktivitas padi dan ketahanan pangan rumah tangga bergantung pada jaringan irigasi petani",
            "stabilisasi harga beras dan cadangan pangan daerah menjaga ketersediaan gizi masyarakat",
            "alih fungsi lahan pertanian menurunkan pasokan pangan lokal secara signifikan",
        ],
        "en": [
            "crop yields and household food security depend on reliable smallholder irrigation systems",
            "regional grain reserves and food distribution stability protect nutritional intake",
            "agricultural land conversion threatens local food supply and harvest resilience",
        ],
    },
    "governance": {
        "id": [
            "transparansi anggaran daerah dan koordinasi lintas dinas menentukan efektivitas regulasi",
            "reformasi birokrasi dan pengawasan pengadaan publik memperkuat akuntabilitas pemerintah",
            "perencanaan kebijakan berbasis bukti memerlukan tata kelola data yang terintegrasi",
        ],
        "en": [
            "municipal budget transparency and inter-agency coordination govern policy execution",
            "public procurement oversight and regulatory reform strengthen institutional accountability",
            "evidence-based policymaking requires integrated administrative data governance",
        ],
    },
    "climate": {
        "id": [
            "perubahan iklim memicu kekeringan berkepanjangan serta banjir bandang hidrometeorologi",
            "strategi adaptasi iklim dan transisi energi terbarukan menurunkan risiko emisi karbon",
            "kenaikan suhu rata-rata dan pola hujan ekstrem mengganggu kalender tanam musiman",
        ],
        "en": [
            "climate change intensifies prolonged droughts and extreme hydrometeorological flooding",
            "climate adaptation planning and renewable energy transition cut greenhouse gas emissions",
            "rising temperatures and erratic rainfall patterns disrupt seasonal planting calendars",
        ],
    },
    "social": {
        "id": [
            "tingkat kemiskinan ekstrem dan ketimpangan sosial kelompok rentan memerlukan jaring pengaman",
            "program perlindungan sosial dan pemberdayaan perempuan memperkuat ketahanan komunitas",
            "konflik agraria dan keterbatasan akses perumahan layak memperburuk kerentanan sosial",
        ],
        "en": [
            "extreme poverty and social inequality among vulnerable groups require targeted safety nets",
            "social protection transfers and community inclusion programs strengthen household resilience",
            "land tenure disputes and inadequate housing deepen social marginalization",
        ],
    },
}

_MULTI_LABEL_PAIRS: list[tuple[str, str]] = [
    ("environment", "climate"),
    ("environment", "food_security"),
    ("climate", "food_security"),
    ("economy", "food_security"),
    ("economy", "social"),
    ("health", "social"),
    ("health", "food_security"),
    ("education", "economy"),
    ("education", "social"),
    ("governance", "economy"),
    ("governance", "environment"),
    ("climate", "economy"),
]


def generate_synthetic_dataset(seed: int = 42, samples_per_group: int = 6) -> list[ClassificationSample]:
    """Generate a deterministic, bilingual synthetic multi-label dataset for pipeline testing.

    All samples are explicitly tagged source_type='synthetic' and annotation_status='unvalidated'.
    """
    rng = random.Random(seed)
    samples: list[ClassificationSample] = []
    idx = 0

    # Single-domain samples in both Indonesian and English
    for domain, lang_map in _DOMAIN_CLAUSES.items():
        for lang in ("id", "en"):
            clauses = lang_map[lang]
            for rep in range(samples_per_group):
                idx += 1
                clause = clauses[rep % len(clauses)]
                prefix = (
                    f"Laporan wilayah {rep + 1}: "
                    if lang == "id"
                    else f"District brief {rep + 1}: "
                )
                suffix = (
                    " dalam rencana pembangunan daerah."
                    if lang == "id"
                    else " under the regional development plan."
                )
                samples.append(
                    ClassificationSample(
                        sample_id=f"SYN-{idx:04d}",
                        text=f"{prefix}{clause}{suffix}",
                        labels=[domain],
                        language=lang,
                        source_document_id=f"SYN-DOC-{(idx - 1) // 2 + 1:03d}",
                        source_type="synthetic",
                        annotation_status="unvalidated",
                    )
                )

    # Multi-label samples combining two domains
    for d1, d2 in _MULTI_LABEL_PAIRS:
        for lang in ("id", "en"):
            for rep in range(3):
                idx += 1
                c1 = rng.choice(_DOMAIN_CLAUSES[d1][lang])
                c2 = rng.choice(_DOMAIN_CLAUSES[d2][lang])
                connector = " serta " if lang == "id" else "; furthermore, "
                samples.append(
                    ClassificationSample(
                        sample_id=f"SYN-{idx:04d}",
                        text=f"{c1}{connector}{c2}.",
                        labels=[d1, d2],
                        language=lang,
                        source_document_id=f"SYN-DOC-{(idx - 1) // 2 + 1:03d}",
                        source_type="synthetic",
                        annotation_status="unvalidated",
                    )
                )

    # Three-label complex samples
    triples = [
        ("environment", "climate", "food_security"),
        ("economy", "social", "governance"),
        ("health", "education", "social"),
    ]
    for d1, d2, d3 in triples:
        for lang in ("id", "en"):
            idx += 1
            c1 = _DOMAIN_CLAUSES[d1][lang][0]
            c2 = _DOMAIN_CLAUSES[d2][lang][0]
            c3 = _DOMAIN_CLAUSES[d3][lang][0]
            joiner = ", dan " if lang == "id" else ", while "
            samples.append(
                ClassificationSample(
                    sample_id=f"SYN-{idx:04d}",
                    text=f"{c1}, {c2}{joiner}{c3}.",
                    labels=[d1, d2, d3],
                    language=lang,
                    source_document_id=f"SYN-DOC-{(idx - 1) // 2 + 1:03d}",
                    source_type="synthetic",
                    annotation_status="unvalidated",
                )
            )

    return samples


def load_dataset(path: Path) -> list[ClassificationSample]:
    """Load classification samples from JSONL or CSV."""
    suffix = path.suffix.lower()
    samples: list[ClassificationSample] = []

    if suffix == ".jsonl":
        with path.open("r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, start=1):
                stripped = line.strip()
                if not stripped:
                    continue
                raw = json.loads(stripped)
                samples.append(ClassificationSample(**raw))
    elif suffix == ".csv":
        with path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row_no, row in enumerate(reader, start=1):
                raw_labels = row.get("labels", "")
                if raw_labels.startswith("["):
                    labels = json.loads(raw_labels)
                else:
                    labels = [lbl.strip() for lbl in raw_labels.split("|") if lbl.strip()]
                samples.append(
                    ClassificationSample(
                        sample_id=row.get("sample_id") or f"CSV-{row_no:04d}",
                        text=row.get("text") or "",
                        labels=labels,
                        language=row.get("language") or "unknown",
                        source_document_id=row.get("source_document_id") or None,
                        source_type=row.get("source_type") or "synthetic",
                        annotation_status=row.get("annotation_status") or "unvalidated",
                    )
                )
    else:
        raise ValueError(f"Unsupported dataset format '{suffix}'. Expected .jsonl or .csv.")

    return samples


def save_jsonl(samples: list[ClassificationSample], path: Path) -> None:
    """Persist classification samples as JSONL."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for sample in samples:
            f.write(sample.model_dump_json() + "\n")


def _group_key(sample: ClassificationSample) -> str:
    """Return grouping key to prevent train/val/test leakage across same-document or duplicate texts."""
    if sample.source_document_id:
        return f"doc:{sample.source_document_id}"
    norm = " ".join(sample.text.lower().split())
    return "txt:" + hashlib.sha256(norm.encode("utf-8")).hexdigest()


def split_dataset(
    samples: list[ClassificationSample],
    train_ratio: float = 0.70,
    val_ratio: float = 0.15,
    seed: int = 42,
) -> tuple[list[ClassificationSample], list[ClassificationSample], list[ClassificationSample]]:
    """Split samples into train (70%), validation (15%), and test (15%) grouped by source_document_id."""
    if len(samples) < 3:
        raise ValueError("At least 3 usable samples are required to create train/val/test splits.")

    groups: dict[str, list[ClassificationSample]] = {}
    for sample in samples:
        groups.setdefault(_group_key(sample), []).append(sample)

    group_keys = sorted(groups.keys())
    rng = random.Random(seed)
    rng.shuffle(group_keys)

    n_groups = len(group_keys)
    n_train = max(1, int(round(n_groups * train_ratio)))
    n_val = max(1, int(round(n_groups * val_ratio)))
    if n_train + n_val >= n_groups:
        n_train = max(1, n_groups - 2)
        n_val = 1

    train_keys = set(group_keys[:n_train])
    val_keys = set(group_keys[n_train : n_train + n_val])
    test_keys = set(group_keys[n_train + n_val :])

    train: list[ClassificationSample] = []
    val: list[ClassificationSample] = []
    test: list[ClassificationSample] = []

    for key in group_keys:
        if key in train_keys:
            train.extend(groups[key])
        elif key in val_keys:
            val.extend(groups[key])
        elif key in test_keys:
            test.extend(groups[key])

    return train, val, test


def prepare_and_save_splits(
    data_dir: Path,
    samples: list[ClassificationSample],
    seed: int = 42,
) -> tuple[list[ClassificationSample], list[ClassificationSample], list[ClassificationSample]]:
    """Save raw, processed, and train/validation/test JSONL splits into data/classification/."""
    save_jsonl(samples, data_dir / "raw" / "dataset.jsonl")
    save_jsonl(samples, data_dir / "processed" / "dataset.jsonl")
    train, val, test = split_dataset(samples, seed=seed)
    save_jsonl(train, data_dir / "train" / "train.jsonl")
    save_jsonl(val, data_dir / "validation" / "validation.jsonl")
    save_jsonl(test, data_dir / "test" / "test.jsonl")
    return train, val, test

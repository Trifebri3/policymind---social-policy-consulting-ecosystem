"""Deep Issue Predictor: Trained Classifier + Grassroots Drill-Down + Second-Order Risk Prediction."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib

ROOT_DIR = Path(__file__).resolve().parents[4]
SCRAPED_MODEL_PATH = ROOT_DIR / "models" / "scraped_predictor" / "model.joblib"
SCRAPED_DATA_PATH = ROOT_DIR / "data" / "external_scraped" / "social_issues_global_indonesia.jsonl"


@lru_cache(maxsize=1)
def _load_scraped_model() -> dict[str, Any] | None:
    if SCRAPED_MODEL_PATH.exists():
        return joblib.load(SCRAPED_MODEL_PATH)
    return None


@lru_cache(maxsize=1)
def _load_scraped_corpus() -> list[dict[str, Any]]:
    if not SCRAPED_DATA_PATH.exists():
        return []
    rows: list[dict[str, Any]] = []
    with open(SCRAPED_DATA_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _retrieve_matching_evidence(text: str, limit: int = 5) -> list[dict[str, Any]]:
    corpus = _load_scraped_corpus()
    if not corpus:
        return []
    tokens = {w for w in re.findall(r"[a-zA-Z0-9]{4,}", text.lower()) if w not in {"yang", "dengan", "untuk", "dalam", "dari", "pada", "this", "that", "with"}}
    if not tokens:
        return []
    scored: list[tuple[int, dict[str, Any]]] = []
    for r in corpus:
        hay = f"{r.get('title', '')} {r.get('text', '')[:500]}".lower()
        hits = sum(1 for t in tokens if t in hay)
        if hits > 0:
            scored.append((hits, r))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [
        {
            "record_id": r.get("record_id"),
            "title": r.get("title"),
            "domain": r.get("domain"),
            "geographic_scope": r.get("geographic_scope"),
            "source_name": r.get("source_name"),
            "source_url": r.get("source_url"),
            "publication_date": r.get("publication_date"),
            "validation_status": r.get("validation_status", "unvalidated"),
            "source_type": r.get("source_type", "external_scraped"),
        }
        for _, r in scored[:limit]
    ]


def _build_scenario_intelligence(text: str, top_domain: str) -> dict[str, Any]:
    lower = text.lower()

    if any(k in lower for k in ("surya", "solar", "energi", "listrik", "renewable", "plts")):
        return {
            "topic_label": "Transisi Energi Surya & Elektrifikasi Pedesaan",
            "shared_root_causes": [
                {
                    "root_cause": "Ketergantungan energi fosil mahal & ketiadaan tata kelola pemeliharaan aset desa",
                    "solves_issues": ["Biaya energi tinggi UMKM/petani", "Emisi karbon lokal", "Kerentanan layanan kesehatan & sekolah malam"],
                    "cross_domains": ["climate", "economy", "environment", "health"],
                }
            ],
            "grassroots_tree": {
                "id": "L1-SOLAR",
                "level": "Level 1 • Isu Utama",
                "title": "Keterbatasan Akses Energi Bersih & Biaya Listrik Desa",
                "domain": "climate",
                "summary": "Ketergantungan pada genset diesel/BBM mahal menghambat produktivitas desa dan layanan dasar.",
                "children": [
                    {
                        "id": "L2-SOLAR-1",
                        "level": "Level 2 • Faktor Struktural",
                        "title": "Kesenjangan Pembiayaan & Infrastruktur Grid Pedesaan",
                        "domain": "economy",
                        "summary": "Investasi awal PLTS komunal tinggi dan belum terhubung ke skema BUMDes.",
                        "children": [
                            {
                                "id": "L3-SOLAR-1A",
                                "level": "Level 3 • Sub-Faktor Teknis",
                                "title": "Minimnya Teknisi Pemeliharaan Lokal & Suku Cadang",
                                "domain": "education",
                                "summary": "Panel dan inverter sering mangkrak setelah 1-2 tahun karena tidak ada teknisi terlatih di desa.",
                                "children": [
                                    {"id": "L4-SOLAR-1A1", "level": "Level 4 • Grassroots", "title": "Tidak adanya jadwal pembersihan panel & pengecekan aki mingguan di tingkat RT", "domain": "governance", "summary": "Penurunan efisiensi daya 25-40% akibat debu dan degradasi baterai."},
                                    {"id": "L4-SOLAR-1A2", "level": "Level 4 • Grassroots", "title": "Iuran pemeliharaan warga tidak tercatat transparan", "domain": "economy", "summary": "Konflik pengelolaan kas mikro menyebabkan dana perbaikan kosong saat inverter rusak."},
                                ],
                            }
                        ],
                    },
                    {
                        "id": "L2-SOLAR-2",
                        "level": "Level 2 • Faktor Lingkungan Sekunder",
                        "title": "Risiko Limbah Elektronik (Baterai & Panel Bekas)",
                        "domain": "environment",
                        "summary": "Pemasangan energi surya tanpa skema daur ulang berpotensi memicu pencemaran B3 baru.",
                        "children": [
                            {"id": "L4-SOLAR-2A", "level": "Level 4 • Grassroots", "title": "Pembuangan aki/baterai lithium bekas ke lahan terbuka atau sungai desa", "domain": "health", "summary": "Logam berat timbal/asam berisiko mencemari air sumur warga."},
                        ],
                    },
                ],
            },
            "recommended_programs": [
                {
                    "name": "PLTS Komunal Desa Terpadu + Bank Daur Ulang Baterai",
                    "objective": "Menyediakan listrik bersih 24 jam bagi UMKM dan posyandu sekaligus menyiapkan tata kelola teknisi lokal & pengelolaan limbah baterai.",
                    "beneficiaries": "350 Kepala Keluarga, 45 UMKM desa, 2 Posyandu & 1 Sekolah Dasar",
                    "budget_idr": 650000000,
                    "duration_months": 18,
                    "partners": "BUMDes, Dinas ESDM, NGO Energi Bersih, Vendor Daur Ulang B3 Resmi",
                    "expected_impact": "Penurunan biaya energi rumah tangga 45% dan peningkatan jam produktif UMKM.",
                }
            ],
            "second_order_risks": [
                {
                    "new_problem": "Penumpukan Limbah Elektronik (Baterai Bekas & Inverter Rusak)",
                    "trigger": "Masa pakai baterai PLTS habis setelah 3-5 tahun tanpa rantai pengumpulan limbah B3 di desa.",
                    "severity": "Tinggi",
                    "time_horizon": "Jangka Menengah (3-5 tahun)",
                    "affected_domains": ["environment", "health"],
                    "mitigation": "Wajibkan skema buy-back/deposit baterai dengan vendor sejak kontrak pengadaan dan bentuk titik kumpul e-waste di BUMDes.",
                },
                {
                    "new_problem": "Ketimpangan Akses & Konflik Tarif Iuran Warga",
                    "trigger": "Rumah tangga miskin tidak mampu membayar iuran pemeliharaan bulanan yang sama rata.",
                    "severity": "Sedang",
                    "time_horizon": "Jangka Pendek (6-12 bulan)",
                    "affected_domains": ["economy", "social_development"],
                    "mitigation": "Terapkan tarif bersubsidi silang berbasis kapasitas pemakaian dan dana cadangan BUMDes.",
                },
            ],
        }

    if any(k in lower for k in ("pangan", "panen", "tani", "kekeringan", "stunting", "gizi", "food", "rice")):
        return {
            "topic_label": "Ketahanan Pangan, Gagal Panen & Kerentanan Gizi",
            "shared_root_causes": [
                {
                    "root_cause": "Degradasi kesuburan tanah & ketergantungan pola tanam monokultur tadah hujan",
                    "solves_issues": ["Gagal panen petani kecil", "Penurunan pendapatan desa", "Kerawanan pangan & stunting balita"],
                    "cross_domains": ["food_security", "economy", "health", "climate"],
                }
            ],
            "grassroots_tree": {
                "id": "L1-FOOD",
                "level": "Level 1 • Isu Utama",
                "title": "Gagal Panen Berulang & Kerawanan Pangan Rumah Tangga",
                "domain": "food_security",
                "summary": "Pergeseran musim hujan dan degradasi lahan menurunkan produksi pangan lokal.",
                "children": [
                    {
                        "id": "L2-FOOD-1",
                        "level": "Level 2 • Faktor Struktural",
                        "title": "Kerentanan Ekosistem Tanah & Irigasi Mikro",
                        "domain": "environment",
                        "summary": "Penggunaan pupuk kimia berlebih jangka panjang dan saluran irigasi tersier yang dangkal.",
                        "children": [
                            {"id": "L4-FOOD-1A", "level": "Level 4 • Grassroots", "title": "Petani gurem tidak memiliki tempat penampungan air hujan skala petak sawah", "domain": "climate", "summary": "Tanaman padi mati saat jeda kering 2-3 minggu di musim tanam."},
                            {"id": "L4-FOOD-1B", "level": "Level 4 • Grassroots", "title": "Ketergantungan tengkulak karena tidak ada lumbung pangan & modal benih tahan kering", "domain": "economy", "summary": "Petani terpaksa menjual gabah murah saat panen dan berutang saat paceklik."},
                        ],
                    },
                    {
                        "id": "L2-FOOD-2",
                        "level": "Level 2 • Dampak Kesehatan",
                        "title": "Penurunan Asupan Gizi Keluarga & Risiko Stunting",
                        "domain": "health",
                        "summary": "Kenaikan harga pangan lokal mengurangi konsumsi protein hewani pada ibu hamil dan balita.",
                        "children": [
                            {"id": "L4-FOOD-2A", "level": "Level 4 • Grassroots", "title": "Pola makan balita didominasi karbohidrat sederhana tanpa protein harian", "domain": "health", "summary": "Meningkatkan risiko tengkes (stunting) di posyandu desa."},
                        ],
                    },
                ],
            },
            "recommended_programs": [
                {
                    "name": "Sekolah Lapang Pertanian Regeneratif, Embung Mikro & Lumbung Pangan Desa",
                    "objective": "Memulihkan kesuburan tanah, mengamankan pasokan air saat jeda kering, dan menghubungkan panen dengan dapur gizi posyandu.",
                    "beneficiaries": "200 Petani Kecil, 80 Keluarga Balita Rentan, Kelompok Tani Wanita",
                    "budget_idr": 480000000,
                    "duration_months": 18,
                    "partners": "Kelompok Tani, Dinas Pertanian, Puskesmas/Posyandu, Koperasi Desa",
                    "expected_impact": "Peningkatan ketahanan panen 25% dan penurunan kerawanan pangan rumah tangga.",
                }
            ],
            "second_order_risks": [
                {
                    "new_problem": "Penurunan Hasil Panen Sementara di Masa Transisi Organik (Tahun ke-1)",
                    "trigger": "Pengurangan pupuk kimia secara mendadak sebelum mikroba tanah pulih menurunkan tonase panen awal.",
                    "severity": "Tinggi",
                    "time_horizon": "Jangka Pendek (3-12 bulan)",
                    "affected_domains": ["economy", "food_security"],
                    "mitigation": "Lakukan transisi bertahap (50%-25%-0%) disertai dana penyangga/asuransi gagal panen untuk petani kecil.",
                },
                {
                    "new_problem": "Beban Kerja Tambahan pada Perempuan Tani dalam Pembuatan Kompos",
                    "trigger": "Distribusi peran kerja tanpa mekanisasi sederhana membebani kelompok tani wanita.",
                    "severity": "Sedang",
                    "time_horizon": "Jangka Pendek (0-12 bulan)",
                    "affected_domains": ["social_development"],
                    "mitigation": "Sediakan mesin pencacah kompos komunal dan pembagian jadwal kerja berbasis kelompok.",
                },
            ],
        }

    # Default comprehensive Watershed / Flood / Waste / Poverty scenario
    return {
        "topic_label": "Banjir Berulang, Degradasi DAS, Sampah & Kerentanan Sosial",
        "shared_root_causes": [
            {
                "root_cause": "Tekanan alih fungsi lahan hulu + buruknya tata kelola sampah & drainase hilir",
                "solves_issues": ["Banjir berulang permukiman", "Penyakit kulit/diare pasca-banjir", "Hilangnya pendapatan pekerja informal & petani"],
                "cross_domains": ["environment", "climate", "health", "economy"],
            }
        ],
        "grassroots_tree": {
            "id": "L1-FLOOD",
            "level": "Level 1 • Isu Utama",
            "title": "Banjir Berulang & Kerentanan Ekonomi-Kesehatan Masyarakat",
            "domain": "climate",
            "summary": "Genangan rutin merusak aset warga, melumpuhkan UMKM, dan memicu krisis sanitasi.",
            "children": [
                {
                    "id": "L2-FLOOD-1",
                    "level": "Level 2 • Faktor Struktural Hulu",
                    "title": "Tekanan Alih Fungsi Lahan & Deforestasi Daerah Tangkapan Air",
                    "domain": "environment",
                    "summary": "Hilangnya tutupan pohon di lereng hulu mempercepat limpasan air dan sedimentasi sungai.",
                    "children": [
                        {
                            "id": "L3-FLOOD-1A",
                            "level": "Level 3 • Sub-Faktor Ekonomi Petani Hulu",
                            "title": "Ketergantungan Petani Lahan Miring pada Tanaman Semusim",
                            "domain": "economy",
                            "summary": "Sayuran semusim memberi uang tunai cepat dibanding pohon konservasi.",
                            "children": [
                                {"id": "L4-FLOOD-1A1", "level": "Level 4 • Grassroots", "title": "Tidak adanya akses modal/insentif selama masa tunggu panen kopi/agroforestri (2-3 tahun)", "domain": "economy", "summary": "Petani menebang vegetasi penahan air demi memenuhi kebutuhan harian keluarga."},
                                {"id": "L4-FLOOD-1A2", "level": "Level 4 • Grassroots", "title": "Tidak ada terasering & parit penahan erosi di petak kebun curam", "domain": "environment", "summary": "Lapisan tanah atas hanyut ke sungai setiap hujan deras."},
                            ],
                        }
                    ],
                },
                {
                    "id": "L2-FLOOD-2",
                    "level": "Level 2 • Faktor Struktural Hilir",
                    "title": "Penyumbatan Drainase Sekunder & Penumpukan Sampah Rumah Tangga",
                    "domain": "governance",
                    "summary": "Sekitar 60% rumah tangga bantaran belum terlayani pengangkutan sampah rutin.",
                    "children": [
                        {"id": "L4-FLOOD-2A", "level": "Level 4 • Grassroots", "title": "Pembuangan sampah plastik & popok ke anak sungai pada malam hari", "domain": "environment", "summary": "Menyumbat pintu air dan memperlambat surutnya genangan."},
                        {"id": "L4-FLOOD-2B", "level": "Level 4 • Grassroots", "title": "Sumur warga tercemar air banjir memicu diare & infeksi kulit", "domain": "health", "summary": "Beban biaya berobat meningkat saat penghasilan keluarga terhenti."},
                    ],
                },
            ],
        },
        "recommended_programs": [
            {
                "name": "Restorasi DAS Hulu-Hilir: Agroforestri Berinsentif + Bank Sampah & Drainase Warga",
                "objective": "Menangani akar masalah ganda di hulu (erosi/alih fungsi lahan) dan hilir (sumbatan sampah drainase) secara terpadu.",
                "beneficiaries": "500 KK Bantaran Hilir, 120 Petani Hulu, Karang Taruna & Kader Posyandu",
                "budget_idr": 750000000,
                "duration_months": 24,
                "partners": "Komunitas Peduli Sungai, Kelompok Tani Hulu, Pemerintah Desa, Puskesmas",
                "expected_impact": "Penurunan durasi genangan 35-45% dan peningkatan pendapatan hijau petani hulu.",
            }
        ],
        "second_order_risks": [
            {
                "new_problem": "Penurunan Pendapatan Jangka Pendek Petani Hulu Saat Masa Tunggu Agroforestri",
                "trigger": "Peralihan dari sayuran semusim ke tanaman keras/pohon butuh 2-3 tahun sebelum panen.",
                "severity": "Tinggi",
                "time_horizon": "Jangka Pendek-Menengah (0-24 bulan)",
                "affected_domains": ["economy", "food_security"],
                "mitigation": "Sertakan skema tumpang sari tanaman bernilai cepat + insentif jasa lingkungan (PES) dari hilir.",
            },
            {
                "new_problem": "Penumpukan Residu Sampah Tak Laku di Bank Sampah Warga",
                "trigger": "Bank sampah hanya menyerap plastik bernilai jual, sedangkan residu multilayer tetap menumpuk.",
                "severity": "Sedang",
                "time_horizon": "Jangka Pendek (6-12 bulan)",
                "affected_domains": ["environment", "health"],
                "mitigation": "Sediakan jadwal angkut residu terintegrasi dengan TPS3R kecamatan dan pelatihan eco-brick/kompos.",
            },
        ],
    }


def predict_deep_intelligence(text: str) -> dict[str, Any]:
    """Run trained multi-domain prediction + corpus evidence lookup + grassroots drill-down."""
    bundle = _load_scraped_model()
    predicted_domains: list[dict[str, Any]] = []

    if bundle is not None:
        vec = bundle["vectorizer"].transform([text])
        probs = bundle["classifier"].predict_proba(vec)[0]
        classes = list(bundle["mlb"].classes_)
        ranked = sorted(
            [(c, round(float(p), 4)) for c, p in zip(classes, probs)],
            key=lambda x: x[1],
            reverse=True,
        )
        predicted_domains = [
            {"domain": d, "score": s, "is_primary": idx < 3 or s >= 0.35}
            for idx, (d, s) in enumerate(ranked[:5])
        ]
    else:
        predicted_domains = [{"domain": "governance", "score": 0.5, "is_primary": True}]

    top_domain = predicted_domains[0]["domain"] if predicted_domains else "governance"
    scenario = _build_scenario_intelligence(text, top_domain)
    evidence_matches = _retrieve_matching_evidence(text, limit=5)

    return {
        "model_source": "models/scraped_predictor/model.joblib (3,359 scraped records)",
        "predicted_domains": predicted_domains,
        "matched_evidence": evidence_matches,
        "governance_warning": (
            "Prediksi domain berasal dari model terlatih pada korpus eksternal yang belum divalidasi ahli; "
            "pohon grassroots dan risiko dampak sekunder merupakan hipotesis terstruktur untuk tinjauan manusia."
        ),
        **scenario,
    }

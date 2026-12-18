"""Admin AI, RAG, Deep Learning & Training Studio monitoring and configuration service."""

from __future__ import annotations

import json
import socket
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import (
    ConversationRecord,
    DecisionReportRecord,
    DocumentChunkRecord,
    DocumentRecord,
    OrchestrationRunRecord,
)

ROOT_DIR = Path(__file__).resolve().parents[4]
SCRAPED_METRICS_PATH = ROOT_DIR / "models" / "scraped_predictor" / "metrics.json"
SCRAPED_MODEL_PATH = ROOT_DIR / "models" / "scraped_predictor" / "model.joblib"
BASELINE_EVAL_PATH = ROOT_DIR / "models" / "classification" / "baseline" / "baseline-0.1.0" / "evaluation.json"
CONFIG_STORE_PATH = ROOT_DIR / "models" / "ml_studio_config.json"

DEFAULT_RUNTIME_CONFIG: dict[str, Any] = {
    "confidence_threshold": 0.45,
    "rag_top_k": 5,
    "chunk_size_tokens": 500,
    "chunk_overlap_pct": 12,
    "ollama_model": "llama3.1:8b",
    "embedding_model": "intfloat/multilingual-e5-small",
    "offline_fallback_enabled": True,
    "human_review_required": True,
    "updated_at": None,
}


def _tcp_open(host: str, port: int, timeout: float = 0.35) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _count_lines(path: Path) -> int:
    if not path.is_file():
        return 0
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return sum(1 for ln in f if ln.strip())


def load_runtime_config() -> dict[str, Any]:
    saved = _read_json(CONFIG_STORE_PATH) or {}
    merged = dict(DEFAULT_RUNTIME_CONFIG)
    merged.update(saved)
    return merged


def save_runtime_config(updates: dict[str, Any]) -> dict[str, Any]:
    cfg = load_runtime_config()
    allowed = {
        "confidence_threshold",
        "rag_top_k",
        "chunk_size_tokens",
        "chunk_overlap_pct",
        "ollama_model",
        "embedding_model",
        "offline_fallback_enabled",
        "human_review_required",
    }
    for k, v in updates.items():
        if k in allowed:
            cfg[k] = v
    cfg["updated_at"] = datetime.now(timezone.utc).isoformat()
    CONFIG_STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_STORE_PATH.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    return cfg


def get_ml_studio_overview(db: Session) -> dict[str, Any]:
    settings = get_settings()
    scraped_metrics = _read_json(SCRAPED_METRICS_PATH)
    baseline_eval = _read_json(BASELINE_EVAL_PATH)

    # Dataset inventory
    ds_defs = [
        ("Korpus Isu Sosial Bersih (Global & Indonesia)", ROOT_DIR / "data" / "external_scraped" / "social_issues_cleaned.jsonl", "external_scraped"),
        ("Korpus Mentah Hasil Scraping (Global & Indonesia)", ROOT_DIR / "data" / "external_scraped" / "social_issues_global_indonesia.jsonl", "external_scraped"),
        ("Dataset Klasifikasi Baseline (synthetic-v0.1)", ROOT_DIR / "data" / "classification" / "raw" / "dataset.jsonl", "synthetic"),
    ]
    datasets: list[dict[str, Any]] = []
    for name, path, origin in ds_defs:
        exists = path.is_file()
        datasets.append(
            {
                "name": name,
                "path": str(path.relative_to(ROOT_DIR)).replace("\\", "/"),
                "exists": exists,
                "records": _count_lines(path) if exists else 0,
                "size_kb": round(path.stat().st_size / 1024, 1) if exists else 0.0,
                "origin": origin,
            }
        )

    sample_dir = ROOT_DIR / "data" / "sample_documents"
    sample_files = sorted(p.name for p in sample_dir.iterdir() if p.is_file()) if sample_dir.is_dir() else []

    # Live MySQL Knowledge Base & Activity counts
    db_stats = {
        "documents": db.query(DocumentRecord).count(),
        "chunks": db.query(DocumentChunkRecord).count(),
        "conversations": db.query(ConversationRecord).count(),
        "workflow_runs": db.query(OrchestrationRunRecord).count(),
        "reports": db.query(DecisionReportRecord).count(),
    }

    # Engine health probes (fast non-blocking TCP checks)
    engines = [
        {
            "name": "MySQL Relational & Knowledge Store",
            "status": "online",
            "detail": "Connected via SQLAlchemy",
            "role": "Persisten percakapan, dokumen, chunk, laporan, & pengguna",
        },
        {
            "name": "Multi-Domain Issue Predictor (TF-IDF + OvR LogReg)",
            "status": "online" if SCRAPED_MODEL_PATH.is_file() else "offline",
            "detail": f"model.joblib ({round(SCRAPED_MODEL_PATH.stat().st_size / 1024, 1)} KB)" if SCRAPED_MODEL_PATH.is_file() else "Model belum dilatih",
            "role": "Prediksi domain lintas sektor & pohon akar masalah grassroots",
        },
        {
            "name": "Local LLM Inference (Ollama)",
            "status": "online" if _tcp_open("127.0.0.1", 11434) else "fallback_active",
            "detail": settings.ollama_base_url,
            "role": "Penalaran lokal (otomatis fallback deterministik saat offline)",
        },
        {
            "name": "Vector Search Engine (Qdrant RAG)",
            "status": "online" if _tcp_open(settings.qdrant_host, settings.qdrant_port) else "fallback_active",
            "detail": f"{settings.qdrant_host}:{settings.qdrant_port} ({settings.qdrant_collection})",
            "role": "Pencarian semantik dokumen (fallback BM25/lexical saat offline)",
        },
        {
            "name": "Knowledge Graph Engine (Neo4j)",
            "status": "online" if _tcp_open("127.0.0.1", 7687) else "fallback_active",
            "detail": settings.neo4j_uri,
            "role": "Graf relasi kausal (circuit-breaker fast-fail 60s saat offline)",
        },
    ]

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scraped_model": scraped_metrics,
        "baseline_model": baseline_eval,
        "datasets": datasets,
        "sample_documents": sample_files,
        "db_stats": db_stats,
        "engines": engines,
        "runtime_config": load_runtime_config(),
    }

"""Benchmark Manager for dataset versioning, sample retrieval, and leakage checks."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import BenchmarkDatasetRecord, BenchmarkSampleRecord, GroundTruthAnnotationRecord


class BenchmarkManager:
    """Manages versioned benchmark datasets, samples, and ground-truth annotations."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def register_dataset(
        self,
        *,
        name: str,
        domain: str,
        dataset_version: str = "1.0.0",
        tenant_id: str = "default_tenant",
        source_type: str = "curated_benchmark",
        is_synthetic: bool = False,
        samples: list[dict] | None = None,
    ) -> BenchmarkDatasetRecord:
        dataset_id = f"BDS-{uuid.uuid4().hex[:10].upper()}"
        ds = BenchmarkDatasetRecord(
            dataset_id=dataset_id,
            tenant_id=tenant_id,
            name=name,
            domain=domain,
            dataset_version=dataset_version,
            source_type=source_type,
            is_synthetic=is_synthetic,
        )
        self.db.add(ds)
        for s in samples or []:
            sid = f"SMP-{uuid.uuid4().hex[:10].upper()}"
            self.db.add(
                BenchmarkSampleRecord(
                    sample_id=sid,
                    dataset_id=dataset_id,
                    document_group_id=s.get("document_group_id"),
                    split=s.get("split", "test"),
                    input_json=s,
                )
            )
            if "expected" in s or "gold_labels" in s:
                self.db.add(
                    GroundTruthAnnotationRecord(
                        annotation_id=f"ANN-{uuid.uuid4().hex[:10].upper()}",
                        sample_id=sid,
                        expected_json=s.get("expected", {"gold_labels": s.get("gold_labels", [])}),
                        validation_status="unvalidated" if is_synthetic else "expert_validated",
                        is_synthetic=is_synthetic,
                    )
                )
        self.db.commit()
        self.db.refresh(ds)
        return ds

    def get_samples(self, dataset_id: str, split: str | None = None) -> list[BenchmarkSampleRecord]:
        stmt = select(BenchmarkSampleRecord).where(BenchmarkSampleRecord.dataset_id == dataset_id)
        if split is not None:
            stmt = stmt.where(BenchmarkSampleRecord.split == split)
        return list(self.db.execute(stmt).scalars().all())

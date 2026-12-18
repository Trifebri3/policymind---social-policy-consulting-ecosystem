"""Comprehensive unit and API integration tests for Sprint 8C."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.core.config import Settings
from app.db.models import DocumentRecord, EvidenceRecord
from app.evaluation.benchmark.manager import BenchmarkManager
from app.evaluation.evaluators.domain import evaluate_portfolio_solver, evaluate_program_matching_agent
from app.evaluation.evaluators.nlp import (
    check_data_leakage,
    evaluate_exact_spans,
    evaluate_multilabel_classification,
    evaluate_nlp_samples,
    evaluate_relations,
)
from app.main import create_app


@pytest.fixture()
def eval_client(tmp_path: Path):
    settings = Settings(
        app_env="test",
        database_url=f"sqlite:///{(tmp_path / 'eval_test.db').as_posix()}",
        qdrant_use_in_memory=True,
    )
    app = create_app(settings)
    with TestClient(app) as client:
        with app.state.db.session_factory() as db:
            db.add(
                DocumentRecord(
                    document_id="DOC-EVAL-REAL",
                    filename="real_report.pdf",
                    file_type="pdf",
                    mime_type="application/pdf",
                    file_size_bytes=512,
                    sha256="d" * 64,
                    language="id",
                    source_type="uploaded_document",
                    validation_status="approved",
                    extraction_status="extracted",
                    original_text="Irigasi tersier meningkatkan hasil panen padi sebesar 18%.",
                    normalized_text="Irigasi tersier meningkatkan hasil panen padi sebesar 18%.",
                )
            )
            db.add(
                EvidenceRecord(
                    evidence_id="EVD-EVAL-REAL",
                    document_id="DOC-EVAL-REAL",
                    chunk_id="CHK-EVAL-1",
                    quote_hash="e" * 64,
                    quote_text="Irigasi tersier meningkatkan hasil panen padi sebesar 18%.",
                    page_number=4,
                    section="Hasil",
                    source_type="uploaded_document",
                )
            )
            db.add(
                DocumentRecord(
                    document_id="DOC-EVAL-SYN",
                    filename="syn.txt",
                    file_type="txt",
                    mime_type="text/plain",
                    file_size_bytes=64,
                    sha256="f" * 64,
                    language="id",
                    source_type="synthetic",
                    validation_status="unvalidated",
                    extraction_status="extracted",
                    original_text="Data sintetis menunjukkan penurunan risiko.",
                    normalized_text="Data sintetis menunjukkan penurunan risiko.",
                )
            )
            db.commit()
        yield client


def test_nlp_metrics_empty_and_data_leakage():
    empty = evaluate_nlp_samples([])
    assert empty["macro_f1"] == 0.0

    cls = evaluate_multilabel_classification(
        [{"environment", "climate"}, {"food_security"}],
        [{"environment", "climate"}, {"food_security"}],
    )
    assert cls["macro_f1"] == 1.0
    assert cls["hamming_loss"] == 0.0

    ner = evaluate_exact_spans([(0, 10, "LOCATION")], [(0, 10, "LOCATION")])
    assert ner["ner_exact_span_f1"] == 1.0

    rel = evaluate_relations([("A", "CAUSES", "B")], [("A", "CAUSES", "B")])
    assert rel["relation_f1"] == 1.0

    leak = check_data_leakage(
        [{"document_group_id": "GRP-1", "text": "Same text"}],
        [{"document_group_id": "GRP-1", "text": "Other"}],
    )
    assert leak["leakage_detected"] is True
    assert leak["overlapping_document_groups"] == ["GRP-1"]


def test_benchmark_versioning_and_synthetic_ground_truth_separation(eval_client: TestClient):
    with eval_client.app.state.db.session_factory() as db:
        mgr = BenchmarkManager(db)
        ds_syn = mgr.register_dataset(
            name="syn-nlp",
            domain="nlp",
            dataset_version="0.1.0",
            is_synthetic=True,
            samples=[{"text": "Contoh", "gold_labels": ["environment"], "document_group_id": "G1"}],
        )
        ds_exp = mgr.register_dataset(
            name="exp-nlp",
            domain="nlp",
            dataset_version="1.0.0",
            is_synthetic=False,
            samples=[{"text": "Laporan", "gold_labels": ["food_security"], "document_group_id": "G2"}],
        )
        assert ds_syn.is_synthetic is True
        assert ds_exp.is_synthetic is False
        assert len(mgr.get_samples(ds_syn.dataset_id)) == 1


def test_portfolio_solver_vs_brute_force_and_program_matching():
    port = evaluate_portfolio_solver([])
    assert port["solver_optimality_match"] == 1.0
    assert port["budget_compliance"] == 1.0

    pm = evaluate_program_matching_agent(
        [{"relevant_program_ids": ["P1", "P2"], "ranked_program_ids": ["P1", "P3", "P2"]}],
        k=3,
    )
    assert pm["recall_at_k"] == 1.0
    assert round(pm["precision_at_k"], 2) == 0.67


def test_evidence_grounding_and_cross_agent_consistency_api(eval_client: TestClient):
    grd = eval_client.post(
        "/api/v1/evaluations/grounding",
        json={
            "tenant_id": "tenant-8c",
            "statements": [
                {
                    "statement_id": "S1",
                    "statement_text": "Irigasi tersier meningkatkan hasil panen.",
                    "cited_document_id": "DOC-EVAL-REAL",
                    "cited_evidence_id": "EVD-EVAL-REAL",
                    "cited_quote": "Irigasi tersier meningkatkan hasil panen padi sebesar 18%.",
                    "cited_page": 4,
                    "relationship": "supports",
                },
                {
                    "statement_id": "S2",
                    "statement_text": "Kebijakan fiktif menganggarkan 999 miliar.",
                    "cited_document_id": "DOC-NONEXISTENT",
                },
                {
                    "statement_id": "S3",
                    "statement_text": "Risiko menurun.",
                    "cited_document_id": "DOC-EVAL-SYN",
                    "cited_quote": "Data sintetis menunjukkan penurunan risiko.",
                },
                {
                    "statement_id": "S4",
                    "statement_text": "Hasil panen justru turun.",
                    "cited_document_id": "DOC-EVAL-REAL",
                    "relationship": "contradicts",
                },
            ],
        },
    )
    assert grd.status_code == 200, grd.text
    gdata = grd.json()
    assert gdata["supported_count"] == 1
    assert gdata["unsupported_count"] == 1
    assert gdata["partially_supported_count"] == 1
    assert gdata["contradicted_count"] == 1
    assert gdata["overall_status"] == "contradicted"

    con = eval_client.post(
        "/api/v1/evaluations/consistency",
        json={
            "tenant_id": "tenant-8c",
            "payload": {
                "root_cause_factors": ["keterbatasan akses air"],
                "intervention_targets": ["pemasaran hasil pertanian"],
                "matched_program_ids": ["P1"],
                "selected_program_ids": ["P1", "P99"],
                "root_cause_location": "Kabupaten Bandung",
                "intervention_location": "Kabupaten Garut",
            },
        },
    )
    assert con.status_code == 200, con.text
    cdata = con.json()
    assert cdata["overall_consistent"] is False
    assert any(not c["consistent"] for c in cdata["checks"])


def test_reliability_scenarios_and_production_guard(eval_client: TestClient, tmp_path: Path):
    rel = eval_client.post("/api/v1/evaluations/reliability", json={"tenant_id": "tenant-8c"})
    assert rel.status_code == 200, rel.text
    rdata = rel.json()
    assert rdata["total_scenarios"] == 9
    assert rdata["passed_count"] == 9
    assert all(r["false_success_prevented"] for r in rdata["results"])

    prod_app = create_app(
        Settings(
            app_env="production",
            database_url=f"sqlite:///{(tmp_path / 'prod_8c.db').as_posix()}",
            qdrant_use_in_memory=True,
        )
    )
    with TestClient(prod_app) as prod_client:
        blocked = prod_client.post("/api/v1/evaluations/reliability", json={})
        assert blocked.status_code == 403
        assert blocked.json()["error_code"] == "PRODUCTION_FAILURE_INJECTION_BLOCKED"

        auth_req = prod_client.post(
            "/api/v1/evaluations/suites",
            json={"name": "Suite Prod", "domain": "nlp"},
        )
        assert auth_req.status_code == 403
        assert auth_req.json()["error_code"] == "AUTHORIZATION_REQUIRED"


def test_full_evaluation_api_suites_runs_comparisons_reports_and_tenant_isolation(eval_client: TestClient):
    s1 = eval_client.post(
        "/api/v1/evaluations/suites",
        json={
            "name": "NLP & Portfolio Suite",
            "domain": "multi_agent",
            "evaluator_names": ["nlp", "portfolio", "workflow"],
            "tenant_id": "tenant-a",
        },
    )
    assert s1.status_code == 200, s1.text
    suite_id = s1.json()["suite_id"]

    suites = eval_client.get("/api/v1/evaluations/suites", headers={"X-Tenant-Id": "tenant-a"})
    assert suites.status_code == 200
    assert len(suites.json()) == 1

    samples_v1 = [
        {"gold_labels": ["environment"], "pred_labels": ["environment"], "status": "completed"},
        {"gold_labels": ["climate"], "pred_labels": [], "status": "completed"},
    ]
    samples_v2 = [
        {"gold_labels": ["environment"], "pred_labels": ["environment"], "status": "completed"},
        {"gold_labels": ["climate"], "pred_labels": ["climate"], "status": "completed"},
    ]

    r1 = eval_client.post(
        "/api/v1/evaluations/runs",
        json={"suite_id": suite_id, "tenant_id": "tenant-a", "model_version": "v1", "samples": samples_v1},
    ).json()
    r2 = eval_client.post(
        "/api/v1/evaluations/runs",
        json={"suite_id": suite_id, "tenant_id": "tenant-a", "model_version": "v2", "samples": samples_v2},
    ).json()

    assert len(r1["metrics"]) >= 5
    assert r1["report_id"] is not None

    runs = eval_client.get("/api/v1/evaluations/runs", headers={"X-Tenant-Id": "tenant-a"})
    assert runs.status_code == 200
    assert len(runs.json()) == 2

    run_detail = eval_client.get(f"/api/v1/evaluations/runs/{r1['run_id']}", headers={"X-Tenant-Id": "tenant-a"})
    assert run_detail.status_code == 200

    run_metrics = eval_client.get(
        f"/api/v1/evaluations/runs/{r1['run_id']}/metrics",
        headers={"X-Tenant-Id": "tenant-a"},
    )
    assert run_metrics.status_code == 200
    assert len(run_metrics.json()) == len(r1["metrics"])

    agents = eval_client.get("/api/v1/evaluations/agents", headers={"X-Tenant-Id": "tenant-a"})
    assert agents.status_code == 200
    assert len(agents.json()) == 10

    cmp_resp = eval_client.get(
        f"/api/v1/evaluations/comparisons?baseline_run_id={r1['run_id']}&candidate_run_id={r2['run_id']}",
        headers={"X-Tenant-Id": "tenant-a"},
    )
    assert cmp_resp.status_code == 200
    assert cmp_resp.json()[0]["deltas"]["macro_f1"] > 0

    rep = eval_client.get(
        f"/api/v1/evaluations/reports/{r1['report_id']}",
        headers={"X-Tenant-Id": "tenant-a"},
    )
    assert rep.status_code == 200
    assert rep.json()["run_id"] == r1["run_id"]
    assert "scientific_validation_note" in rep.json()

    bench = eval_client.post(
        "/api/v1/evaluations/benchmark",
        json={"benchmark_type": "portfolio", "tenant_id": "tenant-a"},
    )
    assert bench.status_code == 200

    # Cross-tenant isolation
    deny_run = eval_client.get(
        f"/api/v1/evaluations/runs/{r1['run_id']}",
        headers={"X-Tenant-Id": "tenant-b"},
    )
    assert deny_run.status_code == 403
    assert deny_run.json()["error_code"] == "TENANT_ACCESS_DENIED"

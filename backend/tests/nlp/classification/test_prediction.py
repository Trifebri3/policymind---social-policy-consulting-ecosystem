"""Tests for multi-label prediction and Sprint 3B classification API endpoints."""

from fastapi.testclient import TestClient


def test_api_labels_train_predict_models_and_evaluation(client: TestClient):
    # 1. GET /labels
    labels_resp = client.get("/api/v1/classification/labels")
    assert labels_resp.status_code == 200
    labels_body = labels_resp.json()
    assert len(labels_body["labels"]) == 8

    # 2. Predict before training returns structured 404
    pre_pred = client.post("/api/v1/classification/predict", json={"text": "Degradasi lahan pertanian."})
    assert pre_pred.status_code == 404
    assert pre_pred.json()["error_code"] == "MODEL_NOT_FOUND"

    # 3. POST /train
    train_resp = client.post(
        "/api/v1/classification/train",
        json={"random_seed": 42, "max_features": 4000, "optimize_thresholds": True},
    )
    assert train_resp.status_code == 200
    train_body = train_resp.json()
    assert train_body["model"]["model_version"] == "baseline-0.1.0"
    assert train_body["model"]["source_type"] == "synthetic"
    assert train_body["model"]["validation_status"] == "unvalidated"
    assert train_body["evaluation"]["evaluation_scope"] == "synthetic_pipeline_evaluation"
    assert train_body["evaluation"]["macro_f1"] > 0.5

    # 4. POST /predict (Indonesian multi-label)
    pred_id = client.post(
        "/api/v1/classification/predict",
        json={
            "text": "Degradasi lahan pertanian akibat perubahan iklim menurunkan produktivitas petani dan mengancam ketahanan pangan.",
            "text_id": "TXT-ID-01",
        },
    )
    assert pred_id.status_code == 200
    body_id = pred_id.json()
    assert body_id["text_id"] == "TXT-ID-01"
    assert body_id["language"] == "id"
    assert body_id["model_version"] == "baseline-0.1.0"
    assert len(body_id["predictions"]) == 8
    assert len(body_id["predicted_labels"]) >= 1

    # 5. POST /predict (English)
    pred_en = client.post(
        "/api/v1/classification/predict",
        json={
            "text": "Childhood stunting and limited clinic capacity remain urgent public health risks.",
        },
    )
    assert pred_en.status_code == 200
    assert pred_en.json()["language"] == "en"
    assert "health" in pred_en.json()["predicted_labels"]

    # 6. Empty prediction handling with very high threshold override
    pred_empty = client.post(
        "/api/v1/classification/predict",
        json={
            "text": "Public health clinics.",
            "thresholds": {lbl["name"]: 0.9999 for lbl in labels_body["labels"]},
        },
    )
    assert pred_empty.status_code == 200
    assert pred_empty.json()["predicted_labels"] == []

    # 7. GET /models and GET /evaluation
    models_resp = client.get("/api/v1/classification/models")
    assert models_resp.status_code == 200
    assert models_resp.json()["latest_version"] == "baseline-0.1.0"

    eval_resp = client.get("/api/v1/classification/evaluation")
    assert eval_resp.status_code == 200
    assert eval_resp.json()["model_version"] == "baseline-0.1.0"

"""Clean, Deduplicate, Train & Evaluate Multi-Domain Issue Predictor on Scraped Global & Indonesian Data.

Reads data/external_scraped/social_issues_global_indonesia.jsonl,
cleans text (Unicode normalization, URL/HTML/noise removal, exact-text deduplication),
splits into train (70%), validation (15%), test (15%) with random_state=42,
trains TF-IDF (unigram+bigram) + One-vs-Rest LogisticRegression,
saves cleaned dataset & model artifacts to models/scraped_predictor/.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.multiclass import OneVsRestClassifier
from sklearn.preprocessing import MultiLabelBinarizer

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT_DIR / "data" / "external_scraped" / "social_issues_global_indonesia.jsonl"
CLEAN_PATH = ROOT_DIR / "data" / "external_scraped" / "social_issues_cleaned.jsonl"
MODEL_DIR = ROOT_DIR / "models" / "scraped_predictor"


def clean_text(raw: str) -> str:
    txt = unicodedata.normalize("NFKC", raw or "")
    txt = re.sub(r"https?://\S+", " ", txt)
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt


def main() -> None:
    raw_count = 0
    seen_texts: set[str] = set()
    cleaned_records: list[dict[str, Any]] = []

    with open(DATA_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            raw_count += 1
            rec = json.loads(line)
            domain = (rec.get("domain") or "").strip()
            cleaned = clean_text(rec.get("text") or "")
            key = cleaned.lower()[:240]
            if not domain or len(cleaned) < 35 or key in seen_texts:
                continue
            seen_texts.add(key)
            rec["cleaned_text"] = cleaned
            cleaned_records.append(rec)

    with open(CLEAN_PATH, "w", encoding="utf-8") as out:
        for r in cleaned_records:
            out.write(json.dumps(r, ensure_ascii=False) + "\n")

    texts = [r["cleaned_text"] for r in cleaned_records]
    labels = [[r["domain"]] for r in cleaned_records]

    mlb = MultiLabelBinarizer()
    Y = mlb.fit_transform(labels)

    X_train, X_temp, Y_train, Y_temp = train_test_split(
        texts, Y, test_size=0.30, random_state=42, stratify=Y
    )
    X_val, X_test, Y_val, Y_test = train_test_split(
        X_temp, Y_temp, test_size=0.50, random_state=42, stratify=Y_temp
    )

    vectorizer = TfidfVectorizer(
        max_features=12000,
        ngram_range=(1, 2),
        min_df=2,
        sublinear_tf=True,
    )
    X_train_vec = vectorizer.fit_transform(X_train)
    X_test_vec = vectorizer.transform(X_test)

    clf = OneVsRestClassifier(
        LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)
    )
    clf.fit(X_train_vec, Y_train)

    Y_pred_prob = clf.predict_proba(X_test_vec)
    Y_pred = (Y_pred_prob >= 0.45).astype(int)

    macro_f1 = float(f1_score(Y_test, Y_pred, average="macro", zero_division=0))
    micro_f1 = float(f1_score(Y_test, Y_pred, average="micro", zero_division=0))
    weighted_f1 = float(f1_score(Y_test, Y_pred, average="weighted", zero_division=0))
    exact_acc = float(accuracy_score(Y_test, Y_pred))

    report = classification_report(
        Y_test, Y_pred, target_names=list(mlb.classes_), output_dict=True, zero_division=0
    )

    # Top-1 argmax confusion matrix across the 8 domains on held-out test split (502 records)
    y_true_idx = np.argmax(Y_test, axis=1)
    y_pred_idx = np.argmax(Y_pred_prob, axis=1)
    cm = confusion_matrix(y_true_idx, y_pred_idx, labels=list(range(len(mlb.classes_)))).tolist()

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump({"vectorizer": vectorizer, "classifier": clf, "mlb": mlb}, MODEL_DIR / "model.joblib")

    summary = {
        "raw_records": raw_count,
        "cleaned_unique_records": len(cleaned_records),
        "duplicates_or_noise_removed": raw_count - len(cleaned_records),
        "splits": {"train": len(X_train), "validation": len(X_val), "test": len(X_test)},
        "classes": list(mlb.classes_),
        "vocabulary_size": len(vectorizer.vocabulary_),
        "metrics_test_split": {
            "macro_f1": round(macro_f1, 4),
            "micro_f1": round(micro_f1, 4),
            "weighted_f1": round(weighted_f1, 4),
            "subset_accuracy": round(exact_acc, 4),
        },
        "confusion_matrix": {
            "labels": list(mlb.classes_),
            "matrix": cm,
        },
        "per_class": {
            cls: {
                "precision": round(report[cls]["precision"], 4),
                "recall": round(report[cls]["recall"], 4),
                "f1": round(report[cls]["f1-score"], 4),
                "support": int(report[cls]["support"]),
            }
            for cls in mlb.classes_
        },
        "governance_note": "Trained on cleaned external_scraped corpus; scores are uncalibrated candidate predictions requiring human review.",
    }
    (MODEL_DIR / "metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("=== CLEANED PREDICTOR SUMMARY ===")
    print(f"Raw: {raw_count} -> Cleaned Unique: {len(cleaned_records)} (Removed: {raw_count - len(cleaned_records)})")
    print("Splits:", summary["splits"])
    print("Test Metrics:", summary["metrics_test_split"])
    print("Vocabulary size:", summary["vocabulary_size"])


if __name__ == "__main__":
    main()

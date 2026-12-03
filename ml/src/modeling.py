"""Pipeline Tahap 3: Training, evaluasi, pemilihan model terbaik, dan penyimpanan artefak ML."""

from __future__ import annotations

import json
import os
import warnings
from pathlib import Path
from typing import Any

# Mencegah warning wmic yang sudah deprecated di Windows 11 saat joblib membaca jumlah core CPU
os.environ.setdefault("LOKY_MAX_CPU_COUNT", str(os.cpu_count() or 4))
warnings.filterwarnings("ignore", message=".*physical cores.*")

import joblib
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    recall_score,
)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from .config import SHIFT_DEFINITIONS
from .preprocessing import LAB_PARAMS, build_normal_bounds, encode_categorical_features

ML_DIR = Path(__file__).resolve().parents[1]
ARTIFACTS_DIR = ML_DIR / "artifacts"

# 24 fitur input murni tanpa kebocoran target (tanpa dev_*, tanpa hospital_expire_flag)
FEATURE_COLS = [
    "anchor_age",
    "gender_encoded",
    "shift_encoded",
    "measured_param_count",
    *LAB_PARAMS,
    *[f"is_measured_{p}" for p in LAB_PARAMS],
]

RISK_LABELS = [1, 2, 3, 4]


def split_by_patient(
    df: pd.DataFrame, target_col: str = "risk_level", n_splits: int = 5
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Membagi data latih dan uji per subject_id agar pasien yang sama tidak bocor."""
    splitter = StratifiedGroupKFold(n_splits=n_splits)
    train_idx, test_idx = next(splitter.split(df, df[target_col], df["subject_id"]))

    train_df = df.iloc[train_idx]
    test_df = df.iloc[test_idx]

    return (
        train_df[FEATURE_COLS],
        test_df[FEATURE_COLS],
        train_df[target_col],
        test_df[target_col],
    )


def build_candidate_models(random_state: int = 42) -> dict[str, Any]:
    """Daftar kandidat algoritma klasifikasi standar untuk data tabular klinis."""
    return {
        "Logistic Regression": Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "clf",
                    LogisticRegression(
                        max_iter=2000,
                        class_weight="balanced",
                        random_state=random_state,
                    ),
                ),
            ]
        ),
        "Decision Tree": DecisionTreeClassifier(
            max_depth=8,
            class_weight="balanced",
            random_state=random_state,
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=200,
            class_weight="balanced",
            random_state=random_state,
        ),
        "HistGradientBoosting": HistGradientBoostingClassifier(
            max_iter=150,
            class_weight="balanced",
            random_state=random_state,
        ),
    }


def evaluate_model(model: Any, X_test: pd.DataFrame, y_test: pd.Series) -> dict[str, Any]:
    """Menghitung metrik akurasi, Macro F1, dan recall kasus berat (Level 3 & 4)."""
    y_pred = model.predict(X_test)
    recalls = recall_score(y_test, y_pred, labels=RISK_LABELS, average=None, zero_division=0)

    return {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "macro_f1": round(float(f1_score(y_test, y_pred, average="macro", zero_division=0)), 4),
        "recall_level_3": round(float(recalls[2]), 4),
        "recall_level_4": round(float(recalls[3]), 4),
        "confusion_matrix": confusion_matrix(y_test, y_pred, labels=RISK_LABELS),
        "report": classification_report(
            y_test, y_pred, labels=RISK_LABELS, zero_division=0
        ),
    }


def train_and_compare_models(
    X_train: pd.DataFrame,
    X_test: pd.DataFrame,
    y_train: pd.Series,
    y_test: pd.Series,
) -> tuple[pd.DataFrame, dict[str, Any], dict[str, dict[str, Any]]]:
    """Melatih seluruh model kandidat lalu memeringkat berdasarkan Macro F1."""
    models = build_candidate_models()
    rows: list[dict[str, Any]] = []
    results: dict[str, dict[str, Any]] = {}

    for name, model in models.items():
        model.fit(X_train, y_train)
        metrics = evaluate_model(model, X_test, y_test)
        results[name] = metrics
        rows.append(
            {
                "model": name,
                "accuracy": metrics["accuracy"],
                "macro_f1": metrics["macro_f1"],
                "recall_level_3": metrics["recall_level_3"],
                "recall_level_4": metrics["recall_level_4"],
            }
        )

    comparison_df = (
        pd.DataFrame(rows)
        .sort_values(["macro_f1", "recall_level_4"], ascending=False)
        .reset_index(drop=True)
    )
    return comparison_df, models, results


def compute_top_features(
    model: Any, X_test: pd.DataFrame, y_test: pd.Series, top_n: int = 10
) -> pd.DataFrame:
    """Menghitung kontribusi tiap fitur terhadap akurasi prediksi pada data uji."""
    perm = permutation_importance(
        model,
        X_test,
        y_test,
        n_repeats=5,
        scoring="f1_macro",
        random_state=42,
    )
    importance_df = pd.DataFrame(
        {
            "fitur": X_test.columns,
            "importance_mean": perm.importances_mean.round(4),
        }
    )
    return importance_df.sort_values("importance_mean", ascending=False).head(top_n).reset_index(drop=True)


def save_model_artifact(
    model: Any,
    model_name: str,
    metrics_row: dict[str, Any],
    output_dir: Path = ARTIFACTS_DIR,
) -> tuple[Path, Path]:
    """Menyimpan bundle model terlatih (.joblib) dan ringkasan metrik (.json)."""
    output_dir.mkdir(parents=True, exist_ok=True)
    model_path = output_dir / "risk_classifier.joblib"
    metrics_path = output_dir / "model_metrics.json"

    bundle = {
        "model": model,
        "model_name": model_name,
        "feature_columns": FEATURE_COLS,
        "risk_labels": RISK_LABELS,
    }
    joblib.dump(bundle, model_path)

    with metrics_path.open("w", encoding="utf-8") as handle:
        json.dump({"best_model": model_name, "metrics": metrics_row}, handle, indent=2)

    return model_path, metrics_path


def build_single_sample_row(
    lab_values: dict[str, float],
    anchor_age: int = 58,
    gender: str = "M",
    shift_key: str = "sore",
) -> pd.DataFrame:
    """Mengonversi input lab pasien baru menjadi 1 baris siap prediksi model."""
    bounds = build_normal_bounds()
    row: dict[str, Any] = {
        "anchor_age": anchor_age,
        "gender": gender,
        "shift_jaga": SHIFT_DEFINITIONS.get(shift_key, SHIFT_DEFINITIONS["sore"]),
        "measured_param_count": sum(1 for p in LAB_PARAMS if p in lab_values),
    }

    for param, (low, high) in bounds.items():
        if param in lab_values and lab_values[param] is not None:
            row[param] = float(lab_values[param])
            row[f"is_measured_{param}"] = 1
        else:
            row[param] = (low + high) / 2.0
            row[f"is_measured_{param}"] = 0

    df_sample = encode_categorical_features(pd.DataFrame([row]))
    return df_sample[FEATURE_COLS]

"""Pipeline Tahap 3: Training, evaluasi klinis & probabilistik, pemilihan model terbaik,
dan penyimpanan artefak ML untuk klasifikasi risiko luaran klinis (non-if-else).
"""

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
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    classification_report,
    confusion_matrix,
    f1_score,
    log_loss,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from .config import SHIFT_DEFINITIONS
from .preprocessing import (
    CLINICAL_OUTCOME_TARGET_DEFINITION,
    LAB_PARAMS,
    encode_categorical_features,
)

ML_DIR = Path(__file__).resolve().parents[1]
ARTIFACTS_DIR = ML_DIR / "artifacts"
ARCHITECTURE_MODE = "hybrid_clinical_outcome_ml_plus_rs_jih_guardrail"

# 24 fitur input murni yang benar-benar tersedia saat hasil LIS masuk
# (bebas kebocoran target: tanpa hospital_expire_flag, icu_*, los_*, discharge_location, maupun dev_*)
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
    """Daftar 4 kandidat algoritma klasifikasi tabular klinis (anti-imputation leakage).

    - Model pembanding (LogisticRegression, DecisionTree, RandomForest) memakai SimpleImputer
      di dalam Pipeline sehingga statistik imputasi hanya dihitung pada X_train di tiap fold.
    - HistGradientBoosting menangani nilai NaN secara native tanpa imputasi artifisial.
    """
    return {
        "Logistic Regression": Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median", keep_empty_features=True)),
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
        "Decision Tree": Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median", keep_empty_features=True)),
                (
                    "clf",
                    DecisionTreeClassifier(
                        max_depth=8,
                        class_weight="balanced",
                        random_state=random_state,
                    ),
                ),
            ]
        ),
        "Random Forest": Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median", keep_empty_features=True)),
                (
                    "clf",
                    RandomForestClassifier(
                        n_estimators=200,
                        class_weight="balanced",
                        random_state=random_state,
                    ),
                ),
            ]
        ),
        "HistGradientBoosting": HistGradientBoostingClassifier(
            max_iter=150,
            class_weight="balanced",
            early_stopping=False,
            random_state=random_state,
        ),
    }


def _align_proba_matrix(model: Any, X_test: pd.DataFrame) -> np.ndarray | None:
    """Menyelaraskan output predict_proba model ke urutan kelas penuh RISK_LABELS [1, 2, 3, 4]."""
    if not hasattr(model, "predict_proba"):
        return None
    raw_proba = np.asarray(model.predict_proba(X_test), dtype=float)
    model_classes = [int(c) for c in model.classes_]
    aligned = np.zeros((len(X_test), len(RISK_LABELS)), dtype=float)
    label_to_col = {lbl: idx for idx, lbl in enumerate(RISK_LABELS)}
    for src_idx, cls in enumerate(model_classes):
        if cls in label_to_col:
            aligned[:, label_to_col[cls]] = raw_proba[:, src_idx]
    row_sums = aligned.sum(axis=1, keepdims=True)
    aligned = np.divide(aligned, np.where(row_sums > 0, row_sums, 1.0))
    return aligned


def evaluate_model(model: Any, X_test: pd.DataFrame, y_test: pd.Series) -> dict[str, Any]:
    """Menghitung metrik klasifikasi (Accuracy, Macro F1, Recall L3/L4) serta probabilistik (ROC-AUC, Brier, LogLoss)."""
    y_pred = model.predict(X_test)
    recalls = recall_score(y_test, y_pred, labels=RISK_LABELS, average=None, zero_division=0)

    roc_auc_val: float | None = None
    brier_high_risk: float | None = None
    logloss_val: float | None = None

    proba_full = _align_proba_matrix(model, X_test)
    if proba_full is not None:
        # Brier Score untuk kejadian luaran berat (Level 3 ICU + Level 4 Mortalitas)
        y_high = (np.asarray(y_test, dtype=int) >= 3).astype(int)
        p_high = np.clip(proba_full[:, 2] + proba_full[:, 3], 0.0, 1.0)
        brier_high_risk = round(float(brier_score_loss(y_high, p_high)), 4)

        try:
            proba_clipped = np.clip(proba_full, 1e-7, 1.0 - 1e-7)
            proba_norm = proba_clipped / proba_clipped.sum(axis=1, keepdims=True)
            logloss_val = round(float(log_loss(y_test, proba_norm, labels=RISK_LABELS)), 4)
        except ValueError:
            logloss_val = None

        # Multi-class ROC-AUC (One-vs-Rest Macro) pada kelas yang hadir di y_test
        try:
            present_labels = sorted(set(int(v) for v in y_test))
            if len(present_labels) == len(RISK_LABELS):
                roc_auc_val = round(
                    float(roc_auc_score(y_test, proba_full, multi_class="ovr", average="macro", labels=RISK_LABELS)),
                    4,
                )
            elif len(present_labels) >= 2:
                per_class_aucs = []
                for lbl in present_labels:
                    col_idx = RISK_LABELS.index(lbl)
                    y_bin = (np.asarray(y_test, dtype=int) == lbl).astype(int)
                    per_class_aucs.append(float(roc_auc_score(y_bin, proba_full[:, col_idx])))
                roc_auc_val = round(float(np.mean(per_class_aucs)), 4)
        except ValueError:
            roc_auc_val = None

    return {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "macro_f1": round(float(f1_score(y_test, y_pred, average="macro", zero_division=0)), 4),
        "recall_level_3": round(float(recalls[2]), 4),
        "recall_level_4": round(float(recalls[3]), 4),
        "roc_auc_ovr_macro": roc_auc_val,
        "brier_high_risk": brier_high_risk,
        "log_loss": logloss_val,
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
    """Melatih seluruh model kandidat lalu memeringkat berdasarkan Macro F1 & Recall Level 4."""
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
                "roc_auc_ovr_macro": metrics["roc_auc_ovr_macro"],
                "brier_high_risk": metrics["brier_high_risk"],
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
    """Menghitung kontribusi tiap fitur terhadap Macro F1 prediksi pada data uji."""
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
    """Menyimpan bundle model terlatih (.joblib) beserta metadata arsitektur hybrid & metrik (.json)."""
    output_dir.mkdir(parents=True, exist_ok=True)
    model_path = output_dir / "risk_classifier.joblib"
    metrics_path = output_dir / "model_metrics.json"

    bundle = {
        "model": model,
        "model_name": model_name,
        "feature_columns": FEATURE_COLS,
        "risk_labels": RISK_LABELS,
        "architecture_mode": ARCHITECTURE_MODE,
        "target_definition": CLINICAL_OUTCOME_TARGET_DEFINITION,
        "missing_value_strategy": "native_nan_with_missingness_indicators",
    }
    joblib.dump(bundle, model_path)

    with metrics_path.open("w", encoding="utf-8") as handle:
        json.dump(
            {
                "best_model": model_name,
                "architecture_mode": ARCHITECTURE_MODE,
                "target_definition": CLINICAL_OUTCOME_TARGET_DEFINITION,
                "metrics": metrics_row,
            },
            handle,
            indent=2,
            ensure_ascii=False,
        )

    return model_path, metrics_path


def build_single_sample_row(
    lab_values: dict[str, float],
    anchor_age: int = 58,
    gender: str = "M",
    shift_key: str = "sore",
) -> pd.DataFrame:
    """Mengonversi input lab pasien baru menjadi 1 baris fitur (mempertahankan NaN untuk tes tak diukur)."""
    row: dict[str, Any] = {
        "anchor_age": anchor_age,
        "gender": gender,
        "shift_jaga": SHIFT_DEFINITIONS.get(shift_key, SHIFT_DEFINITIONS["sore"]),
        "measured_param_count": sum(1 for p in LAB_PARAMS if p in lab_values and lab_values[p] is not None),
    }

    for param in LAB_PARAMS:
        if param in lab_values and lab_values[param] is not None:
            row[param] = float(lab_values[param])
            row[f"is_measured_{param}"] = 1
        else:
            row[param] = np.nan
            row[f"is_measured_{param}"] = 0

    df_sample = encode_categorical_features(pd.DataFrame([row]))
    return df_sample[FEATURE_COLS]

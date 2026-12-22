"""Pipeline Tahap 4: 5-Fold Cross-Validation, Hyperparameter Tuning, & Kalibrasi Probabilitas
berbasis grup subject_id (tanpa kebocoran pasien).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import RandomizedSearchCV, StratifiedGroupKFold

from .modeling import (
    ARCHITECTURE_MODE,
    ARTIFACTS_DIR,
    FEATURE_COLS,
    build_candidate_models,
    evaluate_model,
    save_model_artifact,
)
from .preprocessing import CLINICAL_OUTCOME_TARGET_DEFINITION

# Ruang pencarian hyperparameter untuk HistGradientBoostingClassifier
HGB_PARAM_DISTRIBUTIONS: dict[str, list[Any]] = {
    "learning_rate": [0.03, 0.05, 0.08, 0.1, 0.15],
    "max_iter": [100, 150, 200, 250],
    "max_leaf_nodes": [15, 31, 63],
    "max_depth": [3, 4, 6, 8, None],
    "min_samples_leaf": [5, 10, 20, 30],
    "l2_regularization": [0.0, 0.1, 1.0, 5.0],
}


def _safe_mean(series: pd.Series) -> float | None:
    clean = pd.to_numeric(series, errors="coerce").dropna()
    if clean.empty:
        return None
    return round(float(clean.mean()), 4)


def run_five_fold_cv(
    df: pd.DataFrame, target_col: str = "risk_level", n_splits: int = 5
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Menjalankan Cross-Validation berbasis grup subject_id pada ke-3 model kandidat."""
    X = df[FEATURE_COLS]
    y = df[target_col]
    groups = df["subject_id"]

    splitter = StratifiedGroupKFold(n_splits=n_splits)
    fold_rows: list[dict[str, Any]] = []

    for fold_idx, (train_idx, test_idx) in enumerate(splitter.split(X, y, groups), start=1):
        X_tr, X_te = X.iloc[train_idx], X.iloc[test_idx]
        y_tr, y_te = y.iloc[train_idx], y.iloc[test_idx]

        # Buat instance model baru per fold agar bobot latihan & imputer selalu bersih
        models = build_candidate_models()
        for model_name, model in models.items():
            model.fit(X_tr, y_tr)
            metrics = evaluate_model(model, X_te, y_te)
            fold_rows.append(
                {
                    "fold": fold_idx,
                    "model": model_name,
                    "accuracy": metrics["accuracy"],
                    "macro_f1": metrics["macro_f1"],
                    "recall_level_3": metrics["recall_level_3"],
                    "recall_level_4": metrics["recall_level_4"],
                    "roc_auc_ovr_macro": metrics["roc_auc_ovr_macro"],
                    "brier_high_risk": metrics["brier_high_risk"],
                }
            )

    fold_df = pd.DataFrame(fold_rows)
    summary_df = (
        fold_df.groupby("model", as_index=False)
        .agg(
            accuracy_mean=("accuracy", lambda s: round(float(s.mean()), 4)),
            accuracy_std=("accuracy", lambda s: round(float(s.std(ddof=0)), 4)),
            macro_f1_mean=("macro_f1", lambda s: round(float(s.mean()), 4)),
            macro_f1_std=("macro_f1", lambda s: round(float(s.std(ddof=0)), 4)),
            recall_l3_mean=("recall_level_3", lambda s: round(float(s.mean()), 4)),
            recall_l4_mean=("recall_level_4", lambda s: round(float(s.mean()), 4)),
            roc_auc_mean=("roc_auc_ovr_macro", _safe_mean),
            brier_high_risk_mean=("brier_high_risk", _safe_mean),
        )
        .sort_values(["macro_f1_mean", "recall_l4_mean"], ascending=False)
        .reset_index(drop=True)
    )
    return summary_df, fold_df


def _fit_calibrated_hgb(
    best_estimator: HistGradientBoostingClassifier,
    X_train: pd.DataFrame,
    y_train: pd.Series,
    groups_train: pd.Series,
) -> CalibratedClassifierCV | None:
    """Melatih pembungkus CalibratedClassifierCV (Sigmoid) memakai split berbasis pasien."""
    inner_cv = StratifiedGroupKFold(n_splits=3)
    raw_splits = list(inner_cv.split(X_train, y_train, groups_train))

    all_train_classes = set(int(c) for c in y_train.unique())
    valid_splits = [
        (tr, val)
        for tr, val in raw_splits
        if set(int(c) for c in y_train.iloc[tr].unique()) == all_train_classes
        and len(set(int(c) for c in y_train.iloc[val].unique())) >= 2
    ]
    if len(valid_splits) < 2:
        return None

    calibrated = CalibratedClassifierCV(
        estimator=clone(best_estimator),
        method="sigmoid",
        cv=valid_splits,
    )
    calibrated.fit(X_train, y_train)
    return calibrated


def _build_metric_row(label: str, metrics: dict[str, Any]) -> dict[str, Any]:
    return {
        "versi": label,
        "accuracy": metrics["accuracy"],
        "macro_f1": metrics["macro_f1"],
        "recall_level_3": metrics["recall_level_3"],
        "recall_level_4": metrics["recall_level_4"],
        "roc_auc_ovr_macro": metrics["roc_auc_ovr_macro"],
        "brier_high_risk": metrics["brier_high_risk"],
    }


def tune_best_model(
    df: pd.DataFrame,
    target_col: str = "risk_level",
    n_iter: int = 15,
    random_state: int = 42,
) -> dict[str, Any]:
    """Mencari hyperparameter terbaik pada X_train via inner CV pasien, mengkalibrasi probabilitas,
    lalu memilih versi terbaik pada data holdout yang tidak pernah disentuh saat tuning.
    """
    X = df[FEATURE_COLS]
    y = df[target_col]
    groups = df["subject_id"]

    # Pisahkan 1 fold pasien (~20%) sebagai ujian akhir (holdout) yang steril
    outer_cv = StratifiedGroupKFold(n_splits=5)
    train_idx, test_idx = next(outer_cv.split(X, y, groups))

    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
    groups_train = groups.iloc[train_idx]

    # 1. Model Baseline (setelan awal)
    baseline_model = HistGradientBoostingClassifier(
        max_iter=150,
        class_weight="balanced",
        early_stopping=False,
        random_state=random_state,
    )
    baseline_model.fit(X_train, y_train)
    baseline_metrics = evaluate_model(baseline_model, X_test, y_test)

    # 2. Hyperparameter Tuning di dalam X_train memakai 3-Fold CV berbasis subject_id
    inner_cv = StratifiedGroupKFold(n_splits=3)
    base_estimator = HistGradientBoostingClassifier(
        class_weight="balanced",
        early_stopping=False,
        random_state=random_state,
    )
    search = RandomizedSearchCV(
        estimator=base_estimator,
        param_distributions=HGB_PARAM_DISTRIBUTIONS,
        n_iter=n_iter,
        scoring="f1_macro",
        cv=inner_cv,
        n_jobs=1,
        random_state=random_state,
        refit=True,
    )
    search.fit(X_train, y_train, groups=groups_train)

    tuned_model = search.best_estimator_
    tuned_metrics = evaluate_model(tuned_model, X_test, y_test)

    candidates: list[tuple[str, str, Any, dict[str, Any]]] = [
        ("Baseline (Default)", "HistGradientBoosting (Baseline)", baseline_model, baseline_metrics),
        ("Tuned (RandomizedSearchCV)", "HistGradientBoosting (Tuned)", tuned_model, tuned_metrics),
    ]

    # 3. Kalibrasi Probabilitas Sigmoid (Platt Scaling multi-kelas) memakai split pasien di dalam X_train
    calibrated_model = _fit_calibrated_hgb(tuned_model, X_train, y_train, groups_train)
    calibration_applied = calibrated_model is not None
    if calibrated_model is not None:
        calibrated_metrics = evaluate_model(calibrated_model, X_test, y_test)
        candidates.append(
            (
                "Tuned + Calibrated (Sigmoid)",
                "HistGradientBoosting (Tuned + Calibrated)",
                calibrated_model,
                calibrated_metrics,
            )
        )

    comparison_rows = [_build_metric_row(versi, metrics) for versi, _, _, metrics in candidates]
    comparison = pd.DataFrame(comparison_rows)

    # Pilih pemenang: prioritas Macro F1, tie-breaker Recall Level 4, lalu Brier Score terendah
    def rank_key(item: tuple[str, str, Any, dict[str, Any]]) -> tuple[float, float, float]:
        m = item[3]
        brier = m["brier_high_risk"] if m["brier_high_risk"] is not None else 1.0
        return (float(m["macro_f1"]), float(m["recall_level_4"]), -float(brier))

    best_idx, best_candidate = max(enumerate(candidates), key=lambda pair: rank_key(pair[1]))
    _winner_versi, winner_label, winner_model, winner_metrics = best_candidate
    winner_row = comparison_rows[best_idx]

    return {
        "best_params": search.best_params_,
        "best_inner_cv_f1": round(float(search.best_score_), 4),
        "comparison_df": comparison,
        "tuned_metrics": winner_metrics,
        "winner_model": winner_model,
        "winner_label": winner_label,
        "winner_row": winner_row,
        "calibration_applied": calibration_applied,
    }


def save_tuning_report(
    cv_summary_df: pd.DataFrame,
    tuning_result: dict[str, Any],
    output_dir: Path = ARTIFACTS_DIR,
) -> Path:
    """Menyimpan model pemenang ke .joblib dan laporan CV + tuning + kalibrasi ke .json."""
    save_model_artifact(
        tuning_result["winner_model"],
        tuning_result["winner_label"],
        tuning_result["winner_row"],
        output_dir=output_dir,
    )

    report_path = output_dir / "cv_tuning_report.json"
    # Pastikan urutan baris terakhir di holdout_comparison adalah model pemenang agar UI holdout card sinkron
    holdout_records = tuning_result["comparison_df"].to_dict(orient="records")
    winner_versi = tuning_result["winner_row"]["versi"]
    ordered_holdout = [r for r in holdout_records if r["versi"] != winner_versi] + [
        r for r in holdout_records if r["versi"] == winner_versi
    ]

    payload = {
        "architecture_mode": ARCHITECTURE_MODE,
        "target_definition": CLINICAL_OUTCOME_TARGET_DEFINITION,
        "calibration_applied": bool(tuning_result.get("calibration_applied", False)),
        "five_fold_cv_summary": cv_summary_df.to_dict(orient="records"),
        "best_hyperparameters": tuning_result["best_params"],
        "best_inner_cv_macro_f1": tuning_result["best_inner_cv_f1"],
        "holdout_comparison": ordered_holdout,
        "selected_production_model": tuning_result["winner_label"],
    }
    with report_path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False)
    return report_path

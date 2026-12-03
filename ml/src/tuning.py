"""Pipeline Tahap 4: 5-Fold Cross-Validation & Hyperparameter Tuning tanpa kebocoran pasien."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import RandomizedSearchCV, StratifiedGroupKFold

from .modeling import (
    ARTIFACTS_DIR,
    FEATURE_COLS,
    build_candidate_models,
    evaluate_model,
    save_model_artifact,
)

# Ruang pencarian hyperparameter untuk HistGradientBoostingClassifier
HGB_PARAM_DISTRIBUTIONS: dict[str, list[Any]] = {
    "learning_rate": [0.05, 0.08, 0.1, 0.15],
    "max_iter": [100, 150, 200],
    "max_leaf_nodes": [15, 31, 63],
    "max_depth": [4, 6, 8, None],
    "min_samples_leaf": [5, 10, 20, 30],
    "l2_regularization": [0.0, 0.1, 1.0],
}


def run_five_fold_cv(
    df: pd.DataFrame, target_col: str = "risk_level", n_splits: int = 5
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Menjalankan Cross-Validation berbasis grup subject_id pada ke-4 model kandidat."""
    X = df[FEATURE_COLS]
    y = df[target_col]
    groups = df["subject_id"]

    splitter = StratifiedGroupKFold(n_splits=n_splits)
    fold_rows: list[dict[str, Any]] = []

    for fold_idx, (train_idx, test_idx) in enumerate(splitter.split(X, y, groups), start=1):
        X_tr, X_te = X.iloc[train_idx], X.iloc[test_idx]
        y_tr, y_te = y.iloc[train_idx], y.iloc[test_idx]

        # Buat instance model baru per fold agar bobot latihan selalu bersih dari awal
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
                }
            )

    fold_df = pd.DataFrame(fold_rows)
    summary_df = (
        fold_df.groupby("model", as_index=False)
        .agg(
            accuracy_mean=("accuracy", lambda s: round(float(s.mean()), 4)),
            accuracy_std=("accuracy", lambda s: round(float(s.std()), 4)),
            macro_f1_mean=("macro_f1", lambda s: round(float(s.mean()), 4)),
            macro_f1_std=("macro_f1", lambda s: round(float(s.std()), 4)),
            recall_l3_mean=("recall_level_3", lambda s: round(float(s.mean()), 4)),
            recall_l4_mean=("recall_level_4", lambda s: round(float(s.mean()), 4)),
        )
        .sort_values(["macro_f1_mean", "recall_l4_mean"], ascending=False)
        .reset_index(drop=True)
    )
    return summary_df, fold_df


def tune_best_model(
    df: pd.DataFrame,
    target_col: str = "risk_level",
    n_iter: int = 10,
    random_state: int = 42,
) -> dict[str, Any]:
    """Mencari hyperparameter terbaik pada data train via CV dalam, lalu menguji di data holdout."""
    X = df[FEATURE_COLS]
    y = df[target_col]
    groups = df["subject_id"]

    # Pisahkan 1 fold pasien (~20%) sebagai ujian akhir yang tidak ikut disentuh saat tuning
    outer_cv = StratifiedGroupKFold(n_splits=5)
    train_idx, test_idx = next(outer_cv.split(X, y, groups))

    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
    groups_train = groups.iloc[train_idx]

    # 1. Model Baseline (setelan awal)
    baseline_model = HistGradientBoostingClassifier(
        max_iter=150, class_weight="balanced", random_state=random_state
    )
    baseline_model.fit(X_train, y_train)
    baseline_metrics = evaluate_model(baseline_model, X_test, y_test)

    # 2. Hyperparameter Tuning di dalam X_train memakai 3-Fold CV berbasis subject_id
    inner_cv = StratifiedGroupKFold(n_splits=3)
    base_estimator = HistGradientBoostingClassifier(
        class_weight="balanced",
        early_stopping=True,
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

    comparison = pd.DataFrame(
        [
            {
                "versi": "Baseline (Default)",
                "accuracy": baseline_metrics["accuracy"],
                "macro_f1": baseline_metrics["macro_f1"],
                "recall_level_3": baseline_metrics["recall_level_3"],
                "recall_level_4": baseline_metrics["recall_level_4"],
            },
            {
                "versi": "Tuned (RandomizedSearchCV)",
                "accuracy": tuned_metrics["accuracy"],
                "macro_f1": tuned_metrics["macro_f1"],
                "recall_level_3": tuned_metrics["recall_level_3"],
                "recall_level_4": tuned_metrics["recall_level_4"],
            },
        ]
    )

    # Pilih versi paling unggul berdasarkan Macro F1 (tie-breaker: Recall Level 4)
    tuned_wins = (tuned_metrics["macro_f1"], tuned_metrics["recall_level_4"]) >= (
        baseline_metrics["macro_f1"],
        baseline_metrics["recall_level_4"],
    )
    winner_model = tuned_model if tuned_wins else baseline_model
    winner_label = "HistGradientBoosting (Tuned)" if tuned_wins else "HistGradientBoosting (Baseline)"
    winner_row = comparison.iloc[1 if tuned_wins else 0].to_dict()

    return {
        "best_params": search.best_params_,
        "best_inner_cv_f1": round(float(search.best_score_), 4),
        "comparison_df": comparison,
        "tuned_metrics": tuned_metrics,
        "winner_model": winner_model,
        "winner_label": winner_label,
        "winner_row": winner_row,
    }


def save_tuning_report(
    cv_summary_df: pd.DataFrame,
    tuning_result: dict[str, Any],
    output_dir: Path = ARTIFACTS_DIR,
) -> Path:
    """Menyimpan model pemenang ke .joblib dan laporan CV + tuning ke .json."""
    save_model_artifact(
        tuning_result["winner_model"],
        tuning_result["winner_label"],
        tuning_result["winner_row"],
        output_dir=output_dir,
    )

    report_path = output_dir / "cv_tuning_report.json"
    payload = {
        "five_fold_cv_summary": cv_summary_df.to_dict(orient="records"),
        "best_hyperparameters": tuning_result["best_params"],
        "best_inner_cv_macro_f1": tuning_result["best_inner_cv_f1"],
        "holdout_comparison": tuning_result["comparison_df"].to_dict(orient="records"),
        "selected_production_model": tuning_result["winner_label"],
    }
    with report_path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
    return report_path

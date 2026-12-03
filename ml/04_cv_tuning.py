"""Langkah 4 Sains Data: 5-Fold Cross-Validation & Hyperparameter Tuning.

Cara menjalankan dari root e:\\JIH:
    python ml/04_cv_tuning.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ML_DIR = Path(__file__).resolve().parent
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

import pandas as pd  # noqa: E402

from src.config import PROCESSED_DATA_DIR  # noqa: E402
from src.modeling import RISK_LABELS  # noqa: E402
from src.tuning import run_five_fold_cv, save_tuning_report, tune_best_model  # noqa: E402


def main() -> None:
    print("=" * 74)
    print("  JIH CareGuide - Tahap 4: 5-Fold Cross-Validation & Hyperparameter Tuning")
    print("=" * 74)

    df = pd.read_csv(PROCESSED_DATA_DIR / "mimic_demo_ready_ml.csv")
    n_patients = df["subject_id"].nunique()
    print(f"[1/4] Dataset siap uji: {len(df):,} episode dari {n_patients} pasien unik.")

    print("\n[2/4] Menjalankan 5-Fold Cross-Validation (StratifiedGroupKFold per subject_id)...")
    cv_summary_df, fold_df = run_five_fold_cv(df, n_splits=5)

    print("\n--- Rekap 5-Fold Cross-Validation (Rata-rata & Standar Deviasi) ---")
    print(cv_summary_df.to_string(index=False))

    print("\n--- Detail Skor Macro F1 per Lipatan (Fold 1 s.d. Fold 5) ---")
    pivot_f1 = fold_df.pivot(index="model", columns="fold", values="macro_f1").round(4)
    print(pivot_f1.to_string())

    print("\n[3/4] Menjalankan Hyperparameter Tuning (RandomizedSearchCV) pada HistGradientBoosting...", flush=True)
    tuning_result = tune_best_model(df, n_iter=10, random_state=42)

    print("\nSetelan Hyperparameter Terbaik (dari 3-Fold Inner CV):")
    for param_name, param_val in tuning_result["best_params"].items():
        print(f"      - {param_name:20s}: {param_val}")
    print(f"      - Inner CV Macro F1  : {tuning_result['best_inner_cv_f1']}")

    print("\n--- Perbandingan Sebelum vs Sesudah Tuning (Pada Data Holdout 599 Episode) ---")
    print(tuning_result["comparison_df"].to_string(index=False))

    print("\n--- Confusion Matrix Model Terpilih ---")
    cm_df = pd.DataFrame(
        tuning_result["tuned_metrics"]["confusion_matrix"],
        index=[f"Aktual L{lvl}" for lvl in RISK_LABELS],
        columns=[f"Pred L{lvl}" for lvl in RISK_LABELS],
    )
    print(cm_df)

    report_path = save_tuning_report(cv_summary_df, tuning_result)
    print(f"\n[4/4] Model final ({tuning_result['winner_label']}) & laporan lengkap disimpan:")
    print(f"      - Laporan JSON : {report_path}")
    print(f"      - Model Joblib : {report_path.parent / 'risk_classifier.joblib'}")


if __name__ == "__main__":
    main()

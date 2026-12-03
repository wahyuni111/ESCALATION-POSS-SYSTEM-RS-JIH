"""Langkah 3 Sains Data: Training, Evaluasi, & Penyimpanan Model Klasifikasi Risiko.

Cara menjalankan dari root e:\\JIH:
    python ml/03_train_classification.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ML_DIR = Path(__file__).resolve().parent
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

import joblib  # noqa: E402
import pandas as pd  # noqa: E402

from src.config import PROCESSED_DATA_DIR  # noqa: E402
from src.modeling import (  # noqa: E402
    FEATURE_COLS,
    RISK_LABELS,
    build_single_sample_row,
    compute_top_features,
    save_model_artifact,
    split_by_patient,
    train_and_compare_models,
)


def main() -> None:
    print("=" * 72)
    print("  JIH CareGuide - Tahap 3: Training & Evaluasi Model Klasifikasi Risiko")
    print("=" * 72)

    data_path = PROCESSED_DATA_DIR / "mimic_demo_ready_ml.csv"
    df = pd.read_csv(data_path)

    X_train, X_test, y_train, y_test = split_by_patient(df)
    print(f"[1/5] Data split berdasarkan subject_id (anti-patient leakage):")
    print(f"      - Jumlah fitur input (X) : {len(FEATURE_COLS)} kolom klinis murni")
    print(f"      - Data Latih (Train)     : {len(X_train):,} episode")
    print(f"      - Data Uji (Test)        : {len(X_test):,} episode")

    print("\n[2/5] Melatih & membandingkan 4 algoritma klasifikasi...")
    comparison_df, models, results = train_and_compare_models(X_train, X_test, y_train, y_test)
    print("\n--- Perbandingan Performa Model pada Data Uji ---")
    print(comparison_df.to_string(index=False))

    best_name = str(comparison_df.iloc[0]["model"])
    best_model = models[best_name]
    best_metrics = results[best_name]

    print(f"\n[3/5] Model Terbaik: {best_name}")
    print("\n--- Confusion Matrix (Baris = Aktual, Kolom = Prediksi Level 1-4) ---")
    cm_df = pd.DataFrame(
        best_metrics["confusion_matrix"],
        index=[f"Aktual L{lvl}" for lvl in RISK_LABELS],
        columns=[f"Pred L{lvl}" for lvl in RISK_LABELS],
    )
    print(cm_df)

    print("\n--- Classification Report Lengkap ---")
    print(best_metrics["report"])

    print("[4/5] 10 Fitur Klinis Paling Berpengaruh (Permutation Importance):")
    top_features = compute_top_features(best_model, X_test, y_test, top_n=10)
    print(top_features.to_string(index=False))

    model_path, metrics_path = save_model_artifact(
        best_model,
        best_name,
        comparison_df.iloc[0].to_dict(),
    )
    print(f"\n[5/5] Model berhasil disimpan untuk integrasi backend:")
    print(f"      - Model (.joblib) : {model_path}")
    print(f"      - Metrik (.json)  : {metrics_path}")

    # Uji prediksi cepat 2 contoh kasus pasien baru
    loaded = joblib.load(model_path)["model"]
    sample_kritis = build_single_sample_row({"po2": 42.0, "ph": 7.15}, anchor_age=58, gender="M")
    sample_stabil = build_single_sample_row({"kalium": 4.2, "glukosa": 110.0}, anchor_age=45, gender="F")

    print("\n--- Simulasi Prediksi Pasien Baru ---")
    print(f"      - Kasus A (PO2=42, pH=7.15)      -> Prediksi Risk Level: {int(loaded.predict(sample_kritis)[0])}")
    print(f"      - Kasus B (Kalium=4.2, GDS=110)  -> Prediksi Risk Level: {int(loaded.predict(sample_stabil)[0])}")


if __name__ == "__main__":
    main()

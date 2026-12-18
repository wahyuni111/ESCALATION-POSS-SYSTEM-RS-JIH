"""Langkah 2 Sains Data: Preprocessing & Pelabelan Target Outcome Klinis Nyata (Non-if-else).

Cara menjalankan dari root proyek:
    python3 ml/02_preprocessing_labeling.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ML_DIR = Path(__file__).resolve().parent
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

from src.config import PROCESSED_DATA_DIR  # noqa: E402
from src.preprocessing import (  # noqa: E402
    CLINICAL_OUTCOME_TARGET_DEFINITION,
    LAB_PARAMS,
    run_preprocessing_pipeline,
)


def main() -> None:
    print("=" * 74)
    print("  JIH CareGuide - Tahap 2: Preprocessing & Target Outcome Klinis (1-4)")
    print("=" * 74)

    ready_df = run_preprocessing_pipeline()
    out_path = PROCESSED_DATA_DIR / "mimic_demo_ready_ml.csv"

    non_null_core_cols = [
        "risk_level",
        "anchor_age",
        "gender_encoded",
        "shift_encoded",
        *[f"is_measured_{p}" for p in LAB_PARAMS],
    ]
    missing_core = int(ready_df[non_null_core_cols].isna().sum().sum())
    preserved_lab_nan = int(ready_df[LAB_PARAMS].isna().sum().sum())

    print("[1/4] Satuan Trombosit diseragamkan (K/uL -> /uL, rentang 150.000 - 450.000).")
    print("[2/4] Penanda missingness (is_measured_*) dibuat & NaN lab dipertahankan alami:")
    print(f"      - Sisa NaN pada kolom inti & target : {missing_core}")
    print(f"      - NaN lab alami (untuk native HGB)  : {preserved_lab_nan:,} sel")

    print("\n[3/4] Sebaran Target Outcome Klinis Nyata (100% Non-if-else atas Nilai Lab):")
    for lvl, desc in CLINICAL_OUTCOME_TARGET_DEFINITION["levels"].items():
        print(f"      - Level {lvl}: {desc}")

    validation = (
        ready_df.groupby("risk_level")
        .agg(
            jumlah_episode=("hadm_id", "count"),
            jumlah_pasien=("subject_id", "nunique"),
            proporsi_persen=("hadm_id", lambda s: round(len(s) * 100.0 / len(ready_df), 1)),
            mortalitas_persen=("hospital_expire_flag", lambda s: round(s.fillna(0).mean() * 100.0, 1)),
            icu_aktif_24h_persen=("icu_active_or_24h", lambda s: round(s.fillna(0).mean() * 100.0, 1)),
            rata_los_hari=("admission_los_days", lambda s: round(float(s.dropna().mean()), 2) if s.notna().any() else 0.0),
        )
        .reset_index()
    )
    print()
    print(validation.to_string(index=False))

    print(f"\n[4/4] Dataset SIAP LATIH ML (target outcome nyata) berhasil disimpan:")
    print(f"      {out_path}")
    print(f"      Dimensi akhir: {len(ready_df):,} baris x {len(ready_df.columns)} kolom")


if __name__ == "__main__":
    main()

"""Langkah 2 Sains Data: Preprocessing, Feature Engineering, & Pelabelan Risiko (1-4).

Cara menjalankan dari root e:\\JIH:
    python ml/02_preprocessing_labeling.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ML_DIR = Path(__file__).resolve().parent
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

from src.config import PROCESSED_DATA_DIR  # noqa: E402
from src.preprocessing import LAB_PARAMS, run_preprocessing_pipeline  # noqa: E402


def main() -> None:
    print("=" * 68)
    print("  JIH CareGuide - Tahap 2: Preprocessing & Pelabelan Risiko (1-4)")
    print("=" * 68)

    ready_df = run_preprocessing_pipeline()
    out_path = PROCESSED_DATA_DIR / "mimic_demo_ready_ml.csv"

    # Pastikan tidak ada sisa NaN pada 10 kolom lab maupun kolom fitur deviasi
    missing_after = int(ready_df[LAB_PARAMS + ["max_deviation_score", "risk_level"]].isna().sum().sum())

    print(f"[1/4] Satuan Trombosit diseragamkan (K/uL -> /uL, rentang 150.000 - 450.000).")
    print(f"[2/4] Imputasi Reference-Midpoint + indikator is_measured selesai.")
    print(f"      Sisa NaN pada fitur inti & target: {missing_after}")

    print("\n[3/4] Sebaran Label Baseline Risk Level (1-4) & Validasi Klinis Empiris:")
    validation = (
        ready_df.groupby("risk_level")
        .agg(
            jumlah_episode=("hadm_id", "count"),
            proporsi_persen=("hadm_id", lambda s: round(len(s) * 100.0 / len(ready_df), 1)),
            tingkat_kematian_persen=("hospital_expire_flag", lambda s: round(s.mean() * 100.0, 1)),
            rata_lab_abnormal=("abnormal_lab_count", lambda s: round(s.mean(), 2)),
            rata_order_stat=("stat_order_count", lambda s: round(s.mean(), 2)),
        )
        .reset_index()
    )
    print(validation.to_string(index=False))

    print(f"\n[4/4] Dataset SIAP LATIH ML berhasil disimpan:")
    print(f"      {out_path}")
    print(f"      Dimensi akhir: {len(ready_df):,} baris x {len(ready_df.columns)} kolom")


if __name__ == "__main__":
    main()

"""Langkah 1 Sains Data: Eksplorasi & Pembentukan Tabel Fitur dari MIMIC-IV Demo.

Cara menjalankan dari root e:\\JIH:
    python ml/01_eksplorasi_mimic_demo.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# Pastikan folder ml/ masuk dalam sys.path agar modul src dapat diimpor dari mana saja
ML_DIR = Path(__file__).resolve().parent
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

from src.config import PROCESSED_DATA_DIR, load_reference_ranges  # noqa: E402
from src.mimic_loader import (  # noqa: E402
    build_episode_feature_table,
    extract_target_lab_events,
    load_stage1_tables,
    resolve_mimic_dir,
    summarize_lab_parameters,
)


def main() -> None:
    print("=" * 65)
    print("  JIH CareGuide - Eksplorasi Tahap 1: Dataset MIMIC-IV Demo")
    print("=" * 65)

    mimic_dir = resolve_mimic_dir()
    print(f"[1/5] Folder dataset ditemukan di:\n      {mimic_dir}")

    tables = load_stage1_tables(mimic_dir)
    print("\n[2/5] Ukuran 4 tabel utama yang dimuat:")
    for name, df in tables.items():
        print(f"      - {name:12s}: {len(df):,} baris x {len(df.columns)} kolom")

    events_df = extract_target_lab_events(tables)
    print(f"\n[3/5] Hasil filter 10 parameter lab target: {len(events_df):,} baris terukur")

    summary_df = summarize_lab_parameters(events_df)
    print("\n--- Ringkasan 10 Parameter Lab & Satuan Asli di MIMIC-IV ---")
    print(summary_df.to_string(index=False))

    print("\n--- Distribusi Hasil Lab Berdasarkan Shift Jaga ---")
    shift_counts = events_df["shift_jaga"].value_counts()
    for shift_name, total in shift_counts.items():
        print(f"      - {shift_name}: {total:,} pemeriksaan")

    feature_df = build_episode_feature_table(events_df)
    print(f"\n[4/5] Tabel Fitur Siap Latih (Wide Format per Jendela 4 Jam):")
    print(f"      {len(feature_df):,} baris episode x {len(feature_df.columns)} kolom fitur")
    print("\nContoh 5 baris teratas tabel fitur:")
    preview_cols = [
        c
        for c in [
            "subject_id",
            "hadm_id",
            "shift_jaga",
            "anchor_age",
            "gender",
            "abnormal_lab_count",
            "po2",
            "kalium",
            "glukosa",
            "hospital_expire_flag",
        ]
        if c in feature_df.columns
    ]
    print(feature_df[preview_cols].head(5).to_string(index=False))

    # Simpan keluaran bersih ke data/processed/
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    long_out = PROCESSED_DATA_DIR / "mimic_demo_lab_long.csv"
    wide_out = PROCESSED_DATA_DIR / "mimic_demo_features_wide.csv"

    events_df.to_csv(long_out, index=False)
    feature_df.to_csv(wide_out, index=False)

    ref_ranges = load_reference_ranges()
    print(f"\n[5/5] File hasil ekstraksi berhasil disimpan:")
    print(f"      - Format memanjang (long): {long_out}")
    print(f"      - Format fitur (wide)    : {wide_out}")
    print(f"      - Kamus rujukan RS JIH   : {len(ref_ranges)} parameter siap dipetakan.")


if __name__ == "__main__":
    main()

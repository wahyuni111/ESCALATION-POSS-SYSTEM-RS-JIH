"""Utilitas pemuatan, validasi, dan transformasi tabel inti MIMIC-IV."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import (
    CANDIDATE_MIMIC_DIRS,
    ITEMID_TO_PARAM,
    TARGET_LAB_ITEMIDS,
    classify_shift_from_hour,
)


def resolve_mimic_dir(custom_dir: str | Path | None = None) -> Path:
    """Mencari direktori MIMIC-IV yang valid (memiliki subfolder hosp/)."""
    candidates = [Path(custom_dir)] if custom_dir else []
    candidates.extend(CANDIDATE_MIMIC_DIRS)

    for path in candidates:
        if (path / "hosp" / "labevents.csv.gz").exists():
            return path

    searched = "\n  - ".join(str(p) for p in candidates)
    raise FileNotFoundError(
        "Folder dataset MIMIC-IV (yang berisi hosp/labevents.csv.gz) tidak ditemukan.\n"
        f"Lokasi yang sudah dicek:\n  - {searched}\n"
        "Silakan salin folder mimic-iv-clinical-database-demo-2.2 ke data/raw/ "
        "atau isi custom_dir dengan path folder Anda."
    )


def load_stage1_tables(mimic_dir: Path) -> dict[str, pd.DataFrame]:
    """Memuat 4 tabel wajib Tahap 1 dari subfolder hosp/."""
    hosp_dir = mimic_dir / "hosp"
    return {
        "d_labitems": pd.read_csv(hosp_dir / "d_labitems.csv.gz"),
        "labevents": pd.read_csv(hosp_dir / "labevents.csv.gz", low_memory=False),
        "patients": pd.read_csv(hosp_dir / "patients.csv.gz"),
        "admissions": pd.read_csv(hosp_dir / "admissions.csv.gz"),
    }


def extract_target_lab_events(
    tables: dict[str, pd.DataFrame],
) -> pd.DataFrame:
    """Menyaring 10 parameter lab target lalu menggabungkan profil pasien & admisi."""
    target_ids = list(ITEMID_TO_PARAM.keys())
    labevents = tables["labevents"]
    filtered = labevents[labevents["itemid"].isin(target_ids)].copy()

    # Gunakan baris yang memiliki nilai numerik terukur
    filtered["valuenum"] = pd.to_numeric(filtered["valuenum"], errors="coerce")
    filtered = filtered.dropna(subset=["valuenum"]).copy()
    filtered["param_key"] = filtered["itemid"].map(ITEMID_TO_PARAM)

    # Samakan tipe ID (nullable Int64) agar merge aman walau ada hadm_id kosong (rawat jalan)
    for key in ("subject_id", "hadm_id"):
        if key in filtered.columns:
            filtered[key] = pd.to_numeric(filtered[key], errors="coerce").astype("Int64")

    # Gabungkan kamus nama tes (d_labitems)
    d_lab = tables["d_labitems"][["itemid", "label", "fluid", "category"]]
    merged = filtered.merge(d_lab, on="itemid", how="left")

    # Gabungkan demografi pasien (patients)
    patients_df = tables["patients"].copy()
    patients_df["subject_id"] = pd.to_numeric(patients_df["subject_id"], errors="coerce").astype("Int64")
    patient_cols = [
        c for c in ["subject_id", "gender", "anchor_age"] if c in patients_df.columns
    ]
    merged = merged.merge(patients_df[patient_cols], on="subject_id", how="left")

    # Gabungkan konteks rawat inap & outcome (admissions)
    admissions_df = tables["admissions"].copy()
    admissions_df["hadm_id"] = pd.to_numeric(admissions_df["hadm_id"], errors="coerce").astype("Int64")
    adm_cols = [
        c
        for c in ["hadm_id", "admittime", "admission_location", "hospital_expire_flag"]
        if c in admissions_df.columns
    ]
    merged = merged.merge(admissions_df[adm_cols], on="hadm_id", how="left")

    # Ekstrak waktu & shift jaga (catatan: tahun pada MIMIC-IV di-shift, namun jam harian akurat)
    merged["charttime_dt"] = pd.to_datetime(merged["charttime"], errors="coerce")
    if "storetime" in merged.columns:
        merged["storetime_dt"] = pd.to_datetime(merged["storetime"], errors="coerce")
        merged["turnaround_minutes"] = (
            merged["storetime_dt"] - merged["charttime_dt"]
        ).dt.total_seconds() / 60.0
    else:
        merged["turnaround_minutes"] = pd.NA

    merged["chart_hour"] = merged["charttime_dt"].dt.hour
    merged["shift_jaga"] = merged["chart_hour"].apply(classify_shift_from_hour)

    if "flag" in merged.columns:
        merged["is_abnormal"] = (
            merged["flag"].fillna("").astype(str).str.lower().eq("abnormal").astype(int)
        )
    else:
        merged["is_abnormal"] = 0

    if "priority" in merged.columns:
        merged["is_stat"] = (
            merged["priority"].fillna("").astype(str).str.upper().eq("STAT").astype(int)
        )
    else:
        merged["is_stat"] = 0

    # Hitung rasio deviasi relatif terhadap rentang normal bila tersedia
    if {"ref_range_lower", "ref_range_upper"}.issubset(merged.columns):
        merged["is_out_of_ref"] = (
            (merged["valuenum"] < merged["ref_range_lower"])
            | (merged["valuenum"] > merged["ref_range_upper"])
        ).astype(int)

    return merged.sort_values(["subject_id", "charttime_dt"]).reset_index(drop=True)


def summarize_lab_parameters(events_df: pd.DataFrame) -> pd.DataFrame:
    """Membuat ringkasan statistik jumlah data, satuan, rentang nilai, dan abnormalitas."""
    summary = (
        events_df.groupby(["param_key", "itemid", "label", "valueuom"], dropna=False)
        .agg(
            jumlah_baris=("valuenum", "count"),
            jumlah_pasien=("subject_id", "nunique"),
            nilai_min=("valuenum", "min"),
            nilai_median=("valuenum", "median"),
            nilai_max=("valuenum", "max"),
            jumlah_abnormal=("is_abnormal", "sum"),
        )
        .reset_index()
        .sort_values(["param_key", "jumlah_baris"], ascending=[True, False])
    )
    return summary


def build_episode_feature_table(events_df: pd.DataFrame) -> pd.DataFrame:
    """Mengubah data lab format memanjang (long) menjadi tabel fitur lebar (wide) per jam rawat."""
    work = events_df.dropna(subset=["hadm_id", "charttime_dt"]).copy()
    work["episode_window"] = work["charttime_dt"].dt.floor("4h")

    # Pivot 10 parameter lab menjadi kolom fitur terpisah
    lab_wide = work.pivot_table(
        index=["subject_id", "hadm_id", "episode_window"],
        columns="param_key",
        values="valuenum",
        aggfunc="mean",
    )

    # Pastikan semua 10 kolom target konsisten tersedia
    for param in TARGET_LAB_ITEMIDS:
        if param not in lab_wide.columns:
            lab_wide[param] = pd.NA

    lab_wide = lab_wide[list(TARGET_LAB_ITEMIDS.keys())].reset_index()

    # Agregasi fitur konteks pasien, shift, jumlah tes abnormal, dan outcome
    meta = (
        work.groupby(["subject_id", "hadm_id", "episode_window"], as_index=False)
        .agg(
            anchor_age=("anchor_age", "first"),
            gender=("gender", "first"),
            shift_jaga=("shift_jaga", "first"),
            hospital_expire_flag=("hospital_expire_flag", "max"),
            abnormal_lab_count=("is_abnormal", "sum"),
            stat_order_count=("is_stat", "sum"),
            measured_param_count=("param_key", "nunique"),
            avg_turnaround_minutes=("turnaround_minutes", "mean"),
        )
    )

    feature_df = meta.merge(lab_wide, on=["subject_id", "hadm_id", "episode_window"], how="left")
    return feature_df.sort_values(["subject_id", "episode_window"]).reset_index(drop=True)

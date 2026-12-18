"""Utilitas pemuatan, validasi, dan transformasi tabel inti MIMIC-IV.

Menarik 4 tabel utama hosp/ (d_labitems, labevents, patients, admissions) serta
tabel outcome klinis nyata (icu/icustays.csv.gz dengan fallback hosp/transfers.csv.gz)
agar target risiko ML berasal dari luaran klinis aktual pasien, bukan aturan if-else.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .config import (
    CANDIDATE_MIMIC_DIRS,
    ITEMID_TO_PARAM,
    TARGET_LAB_ITEMIDS,
    classify_shift_from_hour,
    load_reference_ranges,
)

# Rentang normal dalam satuan MENTAH MIMIC-IV (sebelum konversi Trombosit K/uL -> /uL)
# Dipakai khusus untuk memilih nilai klinis paling ekstrem dalam jendela 4 jam.
_RAW_NORMAL_BOUNDS_CACHE: dict[str, tuple[float, float]] | None = None


def _get_raw_mimic_normal_bounds() -> dict[str, tuple[float, float]]:
    """Membaca rentang normal RS JIH lalu menyesuaikan Trombosit ke satuan mentah MIMIC (K/uL)."""
    global _RAW_NORMAL_BOUNDS_CACHE
    if _RAW_NORMAL_BOUNDS_CACHE is not None:
        return _RAW_NORMAL_BOUNDS_CACHE

    refs = load_reference_ranges()
    mapping = {
        "po2": "PO2",
        "pco2": "PCO2",
        "ph": "pH",
        "kalium": "Kalium",
        "natrium": "Natrium",
        "glukosa": "Glukosa Sewaktu",
        "laktat": "Laktat",
        "trombosit": "Trombosit",
        "hemoglobin": "Hemoglobin",
    }

    def parse_bound(raw: str) -> float:
        text = raw.strip()
        if "." in text and len(text.split(".")[-1]) == 3:
            return float(text.replace(".", ""))
        return float(text)

    bounds: dict[str, tuple[float, float]] = {}
    for param, ref_key in mapping.items():
        low_s, high_s = refs[ref_key]["normal"].split("-")
        low, high = parse_bound(low_s), parse_bound(high_s)
        if param == "trombosit" and high > 1000:
            # Di labevents MIMIC-IV mentah, trombosit masih bersatuan K/uL (150 - 450)
            low, high = low / 1000.0, high / 1000.0
        bounds[param] = (low, high)

    bounds["troponin"] = (0.0, 0.01)
    _RAW_NORMAL_BOUNDS_CACHE = bounds
    return bounds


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
    """Memuat tabel wajib Tahap 1 dari hosp/ beserta outcome ICU dari icu/icustays.csv.gz."""
    hosp_dir = mimic_dir / "hosp"
    icu_dir = mimic_dir / "icu"

    tables: dict[str, pd.DataFrame] = {
        "d_labitems": pd.read_csv(hosp_dir / "d_labitems.csv.gz"),
        "labevents": pd.read_csv(hosp_dir / "labevents.csv.gz", low_memory=False),
        "patients": pd.read_csv(hosp_dir / "patients.csv.gz"),
        "admissions": pd.read_csv(hosp_dir / "admissions.csv.gz"),
    }

    # Muat tabel perawatan intensif nyata untuk target outcome klinis (non-if-else)
    icustays_path = icu_dir / "icustays.csv.gz"
    transfers_path = hosp_dir / "transfers.csv.gz"
    if icustays_path.exists():
        tables["icustays"] = pd.read_csv(icustays_path)
    elif transfers_path.exists():
        # Fallback: ekstrak interval ruang ICU/CCU dari tabel transfers bila folder icu/ tidak ikut disalin
        transfers = pd.read_csv(transfers_path)
        careunit_str = transfers.get("careunit", pd.Series(dtype=str)).fillna("").astype(str)
        is_icu = careunit_str.str.contains(r"\b(?:ICU|CCU|Intensive|Coronary Care)\b", case=False, regex=True)
        icu_from_transfers = transfers.loc[is_icu, [c for c in ["subject_id", "hadm_id", "intime", "outtime"] if c in transfers.columns]].copy()
        tables["icustays"] = icu_from_transfers
    else:
        tables["icustays"] = pd.DataFrame(columns=["subject_id", "hadm_id", "intime", "outtime"])

    return tables


def _build_icu_lookup(icustays_df: pd.DataFrame | None) -> dict[int, list[tuple[pd.Timestamp, pd.Timestamp]]]:
    """Memetakan setiap hadm_id ke daftar rentang waktu (intime, outtime) perawatan ICU."""
    lookup: dict[int, list[tuple[pd.Timestamp, pd.Timestamp]]] = {}
    if icustays_df is None or icustays_df.empty or "hadm_id" not in icustays_df.columns:
        return lookup

    work = icustays_df.copy()
    work["hadm_id"] = pd.to_numeric(work["hadm_id"], errors="coerce")
    work["intime_dt"] = pd.to_datetime(work.get("intime"), errors="coerce")
    work["outtime_dt"] = pd.to_datetime(work.get("outtime"), errors="coerce")
    work = work.dropna(subset=["hadm_id", "intime_dt"])

    for _, row in work.iterrows():
        hadm = int(row["hadm_id"])
        start = row["intime_dt"]
        end = row["outtime_dt"] if pd.notna(row["outtime_dt"]) else start + pd.Timedelta(hours=24)
        lookup.setdefault(hadm, []).append((start, end))
    return lookup


def _annotate_episode_icu_outcomes(
    df: pd.DataFrame,
    icu_lookup: dict[int, list[tuple[pd.Timestamp, pd.Timestamp]]],
    window_hours: int = 4,
    horizon_hours: int = 24,
) -> pd.DataFrame:
    """Menandai luaran ICU nyata per jendela episode: sedang di ICU atau masuk ICU <= 24 jam."""
    out = df.copy()
    had_icu: list[int] = []
    in_icu: list[int] = []
    icu_24h: list[int] = []

    win_delta = pd.Timedelta(hours=window_hours)
    hor_delta = pd.Timedelta(hours=horizon_hours)

    hadm_vals = out["hadm_id"].tolist()
    ep_vals = pd.to_datetime(out["episode_window"], errors="coerce").tolist()

    for hadm_raw, ep_start in zip(hadm_vals, ep_vals):
        if pd.isna(hadm_raw):
            had_icu.append(0)
            in_icu.append(0)
            icu_24h.append(0)
            continue

        stays = icu_lookup.get(int(hadm_raw), [])
        if not stays:
            had_icu.append(0)
            in_icu.append(0)
            icu_24h.append(0)
            continue

        had_icu.append(1)
        if pd.isna(ep_start):
            in_icu.append(0)
            icu_24h.append(0)
            continue

        ep_end = ep_start + win_delta
        horizon_end = ep_end + hor_delta

        active_flag = 0
        upcoming_flag = 0
        for stay_start, stay_end in stays:
            if stay_start <= ep_end and stay_end >= ep_start:
                active_flag = 1
            if ep_start < stay_start <= horizon_end:
                upcoming_flag = 1

        in_icu.append(active_flag)
        icu_24h.append(upcoming_flag)

    out["had_icu_stay"] = had_icu
    out["in_icu_at_episode"] = in_icu
    out["icu_within_24h"] = icu_24h
    out["icu_active_or_24h"] = ((out["in_icu_at_episode"] == 1) | (out["icu_within_24h"] == 1)).astype(int)
    return out


def extract_target_lab_events(
    tables: dict[str, pd.DataFrame],
) -> pd.DataFrame:
    """Menyaring 10 parameter lab target lalu menggabungkan profil pasien, admisi, & outcome klinis."""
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

    # Gabungkan konteks rawat inap & outcome nyata (admissions)
    admissions_df = tables["admissions"].copy()
    admissions_df["hadm_id"] = pd.to_numeric(admissions_df["hadm_id"], errors="coerce").astype("Int64")

    if {"admittime", "dischtime"}.issubset(admissions_df.columns):
        admit_dt = pd.to_datetime(admissions_df["admittime"], errors="coerce")
        disch_dt = pd.to_datetime(admissions_df["dischtime"], errors="coerce")
        admissions_df["admission_los_days"] = (
            (disch_dt - admit_dt).dt.total_seconds() / 86400.0
        ).clip(lower=0.0).round(2)
    else:
        admissions_df["admission_los_days"] = np.nan

    adm_cols = [
        c
        for c in [
            "hadm_id",
            "admittime",
            "dischtime",
            "deathtime",
            "admission_location",
            "discharge_location",
            "hospital_expire_flag",
            "admission_los_days",
        ]
        if c in admissions_df.columns
    ]
    merged = merged.merge(admissions_df[adm_cols], on="hadm_id", how="left")

    # Tandai riwayat ICU pada level admisi agar selalu terbawa walau build_episode_feature_table dipanggil 1 argumen
    icustays_df = tables.get("icustays")
    if icustays_df is not None and not icustays_df.empty and "hadm_id" in icustays_df.columns:
        icu_hadm_set = set(pd.to_numeric(icustays_df["hadm_id"], errors="coerce").dropna().astype(int).tolist())
        merged["had_icu_stay"] = merged["hadm_id"].apply(
            lambda h: 1 if pd.notna(h) and int(h) in icu_hadm_set else 0
        )
        # Simpan referensi interval ICU pada attrs DataFrame agar build_episode_feature_table tetap kompatibel 1 argumen
        merged.attrs["icu_lookup"] = _build_icu_lookup(icustays_df)
    else:
        merged["had_icu_stay"] = 0
        merged.attrs["icu_lookup"] = {}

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

    # Hitung apakah nilai keluar dari batas rujukan asli MIMIC bila tersedia
    if {"ref_range_lower", "ref_range_upper"}.issubset(merged.columns):
        merged["is_out_of_ref"] = (
            (merged["valuenum"] < merged["ref_range_lower"])
            | (merged["valuenum"] > merged["ref_range_upper"])
        ).astype(int)

    result = merged.sort_values(["subject_id", "charttime_dt"]).reset_index(drop=True)
    result.attrs["icu_lookup"] = merged.attrs.get("icu_lookup", {})
    return result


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


def _compute_clinical_extremity(param_key: str, series: pd.Series, bounds: dict[str, tuple[float, float]]) -> pd.Series:
    """Menghitung skor keparahan/jarak dari rentang normal untuk memilih pembacaan paling ekstrem."""
    low, high = bounds.get(param_key, (0.0, 1.0))
    width = max(high - low, 1e-6)
    midpoint = (low + high) / 2.0

    vals = pd.to_numeric(series, errors="coerce")
    outside_dist = (low - vals).clip(lower=0.0) + (vals - high).clip(lower=0.0)
    # Nilai di luar rentang normal selalu lebih diprioritaskan; tie-breaker memakai jarak dari titik tengah
    return (outside_dist / width) * 100.0 + (vals - midpoint).abs() / width


def build_episode_feature_table(
    events_df: pd.DataFrame,
    icustays_df: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Mengubah data lab memanjang (long) menjadi tabel fitur lebar (wide) per jendela 4 jam.

    Agregasi memakai nilai klinis paling ekstrem (*worst value*) dalam jendela 4 jam agar
    lonjakan kritis tidak teredam oleh rata-rata (mean), serta melampirkan luaran klinis
    nyata pasien (mortalitas RS, status ICU aktif/24 jam, LOS, lokasi pemulangan).
    """
    work = events_df.dropna(subset=["hadm_id", "charttime_dt"]).copy()
    work["episode_window"] = work["charttime_dt"].dt.floor("4h")

    # Pilih 1 pembacaan paling ekstrem per (subject_id, hadm_id, episode_window, param_key)
    raw_bounds = _get_raw_mimic_normal_bounds()
    extremity_scores = pd.Series(0.0, index=work.index, dtype="float64")
    for param_key, idx in work.groupby("param_key").groups.items():
        extremity_scores.loc[idx] = _compute_clinical_extremity(
            str(param_key), work.loc[idx, "valuenum"], raw_bounds
        )
    work["_extremity"] = extremity_scores

    worst_readings = (
        work.sort_values("_extremity", ascending=False)
        .drop_duplicates(subset=["subject_id", "hadm_id", "episode_window", "param_key"], keep="first")
    )

    lab_wide = worst_readings.pivot(
        index=["subject_id", "hadm_id", "episode_window"],
        columns="param_key",
        values="valuenum",
    )

    # Pastikan semua 10 kolom target konsisten tersedia
    for param in TARGET_LAB_ITEMIDS:
        if param not in lab_wide.columns:
            lab_wide[param] = np.nan

    lab_wide = lab_wide[list(TARGET_LAB_ITEMIDS.keys())].reset_index()

    # Agregasi fitur konteks pasien, shift, jumlah tes, dan outcome klinis nyata (bukan fitur input X)
    agg_spec: dict[str, tuple[str, Any]] = {
        "anchor_age": ("anchor_age", "first"),
        "gender": ("gender", "first"),
        "shift_jaga": ("shift_jaga", "first"),
        "hospital_expire_flag": ("hospital_expire_flag", "max"),
        "abnormal_lab_count": ("is_abnormal", "sum"),
        "stat_order_count": ("is_stat", "sum"),
        "measured_param_count": ("param_key", "nunique"),
        "avg_turnaround_minutes": ("turnaround_minutes", "mean"),
    }
    if "had_icu_stay" in work.columns:
        agg_spec["had_icu_stay"] = ("had_icu_stay", "max")
    if "admission_los_days" in work.columns:
        agg_spec["admission_los_days"] = ("admission_los_days", "max")
    if "discharge_location" in work.columns:
        agg_spec["discharge_location"] = ("discharge_location", "first")
    if "deathtime" in work.columns:
        agg_spec["deathtime"] = ("deathtime", "first")

    meta = work.groupby(["subject_id", "hadm_id", "episode_window"], as_index=False).agg(**agg_spec)

    if "had_icu_stay" not in meta.columns:
        meta["had_icu_stay"] = 0
    if "admission_los_days" not in meta.columns:
        meta["admission_los_days"] = np.nan
    if "discharge_location" not in meta.columns:
        meta["discharge_location"] = ""

    # Hitung hours_to_death jika pasien memiliki catatan waktu meninggal
    if "deathtime" in meta.columns:
        death_dt = pd.to_datetime(meta["deathtime"], errors="coerce")
        ep_dt = pd.to_datetime(meta["episode_window"], errors="coerce")
        meta["hours_to_death"] = ((death_dt - ep_dt).dt.total_seconds() / 3600.0).round(2)
        meta = meta.drop(columns=["deathtime"])
    else:
        meta["hours_to_death"] = np.nan

    # Anotasi outcome temporal ICU: apakah pasien sedang di ICU atau masuk ICU <= 24 jam
    icu_lookup = (
        _build_icu_lookup(icustays_df)
        if icustays_df is not None
        else events_df.attrs.get("icu_lookup", {})
    )
    if icu_lookup:
        meta = _annotate_episode_icu_outcomes(meta, icu_lookup)
    else:
        meta["in_icu_at_episode"] = 0
        meta["icu_within_24h"] = 0
        meta["icu_active_or_24h"] = meta["had_icu_stay"].fillna(0).astype(int)

    feature_df = meta.merge(lab_wide, on=["subject_id", "hadm_id", "episode_window"], how="left")
    return feature_df.sort_values(["subject_id", "episode_window"]).reset_index(drop=True)

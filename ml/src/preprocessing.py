"""Pipeline Tahap 2: Standardisasi satuan, target outcome klinis nyata (non-if-else),
penanda missingness alami, encoding fitur, serta safety guardrail RS JIH terpisah untuk inferensi.

Prinsip Sains Data yang Diterapkan:
1. Target `risk_level` (1-4) diturunkan 100% dari luaran klinis aktual rumah sakit MIMIC-IV
   (mortalitas RS, perawatan/eskalasi ICU <= 24 jam, lama rawat inap, dan status pemulangan),
   BUKAN dari aturan `if-else` terhadap 10 nilai lab input (bebas circular labeling).
2. Missing value (`NaN`) pada 10 parameter lab DIPERTAHANKAN secara alami bersama indikator
   biner `is_measured_<param>`, agar HistGradientBoosting memakai native NaN split dan model
   pembanding melakukan imputasi di dalam Pipeline per-fold (bebas imputation leakage).
3. Aturan ambang kritis RS JIH / CLSI GP47 dipisahkan ke `evaluate_rs_jih_guardrail()` dan
   HANYA dipakai pada lapisan safety guardrail saat inferensi (Arsitektur Hybrid).
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from .config import PROCESSED_DATA_DIR, load_reference_ranges

# Urutan tetap 10 parameter lab yang diproses
LAB_PARAMS = [
    "po2",
    "pco2",
    "ph",
    "kalium",
    "natrium",
    "glukosa",
    "laktat",
    "trombosit",
    "hemoglobin",
    "troponin",
]

# Definisi eksplisit target outcome klinis (disimpan ke artefak model & laporan evaluasi)
CLINICAL_OUTCOME_TARGET_DEFINITION: dict[str, Any] = {
    "target_name": "risk_level",
    "labeling_paradigm": "real_clinical_outcome_non_rule_based",
    "uses_lab_thresholds_in_target": False,
    "outcome_sources": [
        "hosp/admissions.csv.gz (hospital_expire_flag, admittime, dischtime, discharge_location)",
        "icu/icustays.csv.gz (intime, outtime; fallback hosp/transfers.csv.gz)",
    ],
    "levels": {
        "4": "Critical Outcome: Mortalitas selama perawatan RS (hospital_expire_flag == 1)",
        "3": "High-Risk Outcome: Bertahan hidup dengan perawatan ICU aktif atau eskalasi ICU <= 24 jam",
        "2": "Moderate-Risk Outcome: Bertahan hidup non-ICU aktif, namun riwayat ICU pada admisi, LOS >= 5 hari, atau pemulangan non-rumah",
        "1": "Stable Outcome: Bertahan hidup tanpa ICU, LOS < 5 hari, dan pulang stabil ke rumah (HOME)",
    },
}

_HOME_DISCHARGE_VALUES = {"", "HOME", "NAN", "NONE"}


def _parse_normal_bounds(normal_text: str) -> tuple[float, float]:
    """Memecah teks rentang normal (contoh '80 - 100' atau '150.000 - 450.000') menjadi float."""
    low_str, high_str = [part.strip() for part in normal_text.split("-")]

    def to_float(raw: str) -> float:
        # Kamus RS JIH memakai titik pemisah ribuan pada Trombosit ('150.000 - 450.000')
        if "." in raw and len(raw.split(".")[-1]) == 3:
            return float(raw.replace(".", ""))
        return float(raw)

    return to_float(low_str), to_float(high_str)


def build_normal_bounds() -> dict[str, tuple[float, float]]:
    """Membaca rentang normal dari kamus RS JIH dan melengkapinya dengan Troponin T."""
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
    bounds = {
        param: _parse_normal_bounds(refs[ref_key]["normal"])
        for param, ref_key in mapping.items()
    }
    # Nilai normal Troponin T (referensi BIDMC/MIMIC-IV: 0.00 - 0.01 ng/mL)
    bounds["troponin"] = (0.0, 0.01)
    return bounds


def standardize_units(df: pd.DataFrame) -> pd.DataFrame:
    """Menyamakan satuan MIMIC-IV dengan kamus RS JIH (Trombosit K/uL -> /uL)."""
    out = df.copy()
    if "trombosit" in out.columns:
        vals = pd.to_numeric(out["trombosit"], errors="coerce")
        # Hanya kalikan 1000 jika masih dalam skala K/uL (< 2000) agar idempoten
        out["trombosit"] = np.where(vals.notna() & (vals < 2000.0), vals * 1000.0, vals)
    return out


def add_deviation_features(
    df: pd.DataFrame, bounds: dict[str, tuple[float, float]]
) -> pd.DataFrame:
    """Menghitung jarak deviasi ternormalisasi dari batas normal (KHUSUS analisis/EDA, bukan fitur/target ML)."""
    out = df.copy()
    dev_cols: list[str] = []

    for param, (low, high) in bounds.items():
        width = max(high - low, 1e-6)
        col_name = f"dev_{param}"
        dev_cols.append(col_name)

        values = pd.to_numeric(out[param], errors="coerce")
        dist_below = (low - values).clip(lower=0.0)
        dist_above = (values - high).clip(lower=0.0)
        out[col_name] = ((dist_below + dist_above) / width).fillna(0.0).round(4)

    out["max_deviation_score"] = out[dev_cols].max(axis=1).round(4)
    out["total_deviation_score"] = out[dev_cols].sum(axis=1).round(4)
    return out


def _classify_clinical_outcome_row(row: pd.Series) -> int:
    """Menetapkan kelas target Level 1-4 murni dari luaran klinis nyata MIMIC-IV (tanpa nilai lab)."""
    expire_flag = int(row.get("hospital_expire_flag", 0) or 0) if pd.notna(row.get("hospital_expire_flag")) else 0
    if expire_flag == 1:
        return 4

    icu_active_or_24h = (
        int(row.get("icu_active_or_24h", 0) or 0)
        if pd.notna(row.get("icu_active_or_24h"))
        else 0
    )
    if icu_active_or_24h == 1:
        return 3

    had_icu = int(row.get("had_icu_stay", 0) or 0) if pd.notna(row.get("had_icu_stay")) else 0
    los_raw = row.get("admission_los_days")
    los_days = float(los_raw) if pd.notna(los_raw) else 0.0

    disch_raw = row.get("discharge_location")
    disch_norm = str(disch_raw).strip().upper() if pd.notna(disch_raw) else ""
    non_home_discharge = disch_norm not in _HOME_DISCHARGE_VALUES

    if had_icu == 1 or los_days >= 5.0 or non_home_discharge:
        return 2

    return 1


def assign_clinical_outcome_risk(df: pd.DataFrame) -> pd.DataFrame:
    """Menetapkan label target `risk_level` (1-4) murni dari luaran klinis nyata MIMIC-IV.

    Tidak memakai satu pun kolom nilai laboratorium sehingga benar-benar bebas dari
    circular / rule-derived labeling.
    """
    required_outcome_cols = {"hospital_expire_flag"}
    missing = required_outcome_cols - set(df.columns)
    if missing:
        raise ValueError(
            f"Kolom luaran klinis MIMIC-IV tidak lengkap untuk pelabelan non-rule-based: {sorted(missing)}"
        )

    out = df.copy()
    out["risk_level"] = out.apply(_classify_clinical_outcome_row, axis=1).astype(int)
    return out


# Alias kompatibilitas bagi script/notebook lama yang memanggil assign_risk_level
assign_risk_level = assign_clinical_outcome_risk


def handle_missing_values(
    df: pd.DataFrame,
    bounds: dict[str, tuple[float, float]],
    impute_midpoint: bool = False,
) -> pd.DataFrame:
    """Membuat indikator biner `is_measured_<param>` dan mempertahankan NaN secara alami.

    Secara default (`impute_midpoint=False`), nilai NaN pada 10 kolom lab TIDAK diisi titik tengah
    sehingga HistGradientBoostingClassifier dapat mempelajari arah split missing value secara native,
    sementara model pembanding (LogisticRegression/DecisionTree) mengimputasi di dalam Pipeline per fold.
    """
    out = df.copy()
    for param, (low, high) in bounds.items():
        values = pd.to_numeric(out[param], errors="coerce")
        out[f"is_measured_{param}"] = values.notna().astype(int)
        if impute_midpoint:
            midpoint = (low + high) / 2.0
            out[param] = values.fillna(midpoint)
        else:
            out[param] = values
    return out


def encode_categorical_features(df: pd.DataFrame) -> pd.DataFrame:
    """Mengubah fitur teks gender dan shift_jaga menjadi angka siap latih model."""
    out = df.copy()
    if "gender" in out.columns:
        out["gender_encoded"] = out["gender"].map({"F": 0, "M": 1}).fillna(-1).astype(int)

    if "shift_jaga" in out.columns:
        shift_map = {
            "Shift Pagi (07.00 - 14.00)": 0,
            "Shift Sore (14.00 - 21.00)": 1,
            "Shift Malam (21.00 - 07.00)": 2,
        }
        out["shift_encoded"] = out["shift_jaga"].map(shift_map).fillna(-1).astype(int)
    return out


def evaluate_rs_jih_guardrail(
    lab_values: dict[str, float],
    bounds: dict[str, tuple[float, float]] | None = None,
) -> dict[str, Any]:
    """Lapisan Safety Guardrail Klinis RS JIH / CLSI GP47 (KHUSUS SAAT INFERENSI, BUKAN TARGET TRAINING).

    Memastikan hasil lab yang telah menembus ambang kritis mengancam nyawa tidak pernah
    mengalami under-triage, sambil melacak secara transparan aturan mana yang terpicu.
    """
    normal_bounds = bounds or build_normal_bounds()
    level = 1
    triggers: list[str] = []

    def val(key: str) -> float | None:
        raw = lab_values.get(key)
        if raw is None:
            return None
        try:
            f = float(raw)
            return None if np.isnan(f) else f
        except (TypeError, ValueError):
            return None

    # Level 4: Critical-Risk (Intervensi Instan < 5 menit)
    po2 = val("po2")
    if po2 is not None and po2 < 55.0:
        level = max(level, 4)
        triggers.append(f"PO2 kritis ({po2:.1f} < 55 mmHg)")

    pco2 = val("pco2")
    if pco2 is not None and (pco2 > 60.0 or pco2 < 20.0):
        level = max(level, 4)
        triggers.append(f"PCO2 kritis ({pco2:.1f} di luar 20–60 mmHg)")

    ph = val("ph")
    if ph is not None and (ph < 7.20 or ph > 7.60):
        level = max(level, 4)
        triggers.append(f"pH darah kritis ({ph:.2f} di luar 7.20–7.60)")

    kalium = val("kalium")
    if kalium is not None and (kalium < 2.5 or kalium > 6.5):
        level = max(level, 4)
        triggers.append(f"Kalium kritis ({kalium:.2f} di luar 2.5–6.5 mEq/L)")

    natrium = val("natrium")
    if natrium is not None and (natrium < 120.0 or natrium > 160.0):
        level = max(level, 4)
        triggers.append(f"Natrium kritis ({natrium:.1f} di luar 120–160 mmol/L)")

    troponin = val("troponin")
    if troponin is not None and troponin > 0.10:
        level = max(level, 4)
        triggers.append(f"Troponin T kritis ({troponin:.3f} > 0.10 ng/mL)")

    # Level 3: Significant-Risk (Siaga Eskalasi < 15 menit)
    glukosa = val("glukosa")
    if glukosa is not None and (glukosa > 450.0 or glukosa < 50.0):
        level = max(level, 3)
        triggers.append(f"Glukosa signifikan ({glukosa:.1f} di luar 50–450 mg/dL)")

    laktat = val("laktat")
    if laktat is not None and laktat > 3.0:
        level = max(level, 3)
        triggers.append(f"Laktat signifikan ({laktat:.2f} > 3.0 mmol/L)")

    trombosit = val("trombosit")
    if trombosit is not None and trombosit < 20000.0:
        level = max(level, 3)
        triggers.append(f"Trombosit signifikan ({trombosit:,.0f} < 20.000 /uL)")

    hemoglobin = val("hemoglobin")
    if hemoglobin is not None and hemoglobin < 6.0:
        level = max(level, 3)
        triggers.append(f"Hemoglobin signifikan ({hemoglobin:.1f} < 6.0 g/dL)")

    if troponin is not None and 0.01 < troponin <= 0.10:
        level = max(level, 3)
        triggers.append(f"Troponin T meningkat ({troponin:.3f} > 0.01 ng/mL)")

    # Level 2: Perhatian Khusus (di luar rentang normal RS JIH)
    if level == 1:
        for param, (low, high) in normal_bounds.items():
            p_val = val(param)
            if p_val is not None and (p_val < low or p_val > high):
                level = max(level, 2)
                triggers.append(f"{param} di luar rentang normal ({low}–{high})")

    return {
        "guardrail_level": level,
        "triggered_rules": triggers,
    }


def run_preprocessing_pipeline(
    input_csv: str | None = None, output_csv: str | None = None
) -> pd.DataFrame:
    """Menjalankan seluruh rangkaian preprocessing Tahap 2 secara berurutan (non-rule-based target)."""
    in_path = input_csv or (PROCESSED_DATA_DIR / "mimic_demo_features_wide.csv")
    out_path = output_csv or (PROCESSED_DATA_DIR / "mimic_demo_ready_ml.csv")

    raw_df = pd.read_csv(in_path)
    bounds = build_normal_bounds()

    # Urutan wajib:
    # 1. Samakan satuan -> 2. Hitung deviasi diagnostik (EDA only) ->
    # 3. Label target dari outcome klinis nyata (mortalitas/ICU/LOS) ->
    # 4. Buat indikator missingness (pertahankan NaN alami) -> 5. Encoding kategori
    step1 = standardize_units(raw_df)
    step2 = add_deviation_features(step1, bounds)
    step3 = assign_clinical_outcome_risk(step2)
    step4 = handle_missing_values(step3, bounds, impute_midpoint=False)
    ready_df = encode_categorical_features(step4)

    ready_df.to_csv(out_path, index=False)
    return ready_df

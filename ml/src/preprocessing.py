"""Pipeline Tahap 2: Standardisasi satuan, feature engineering, pelabelan risiko, dan penanganan missing value."""

from __future__ import annotations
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

def _parse_normal_bounds(normal_text: str) -> tuple[float, float]:
    """Memecah teks rentang normal (contoh '80 - 100' atau '150.000 - 450.000') menjadi float."""
    low_str, high_str = [part.strip() for part in normal_text.split("-")]
    # Kamus RS JIH memakai titik pemisah ribuan pada Trombosit ('150.000 - 450.000')
    def to_float(raw: str) -> float:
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
        out["trombosit"] = pd.to_numeric(out["trombosit"], errors="coerce") * 1000.0
    return out


def add_deviation_features(
    df: pd.DataFrame, bounds: dict[str, tuple[float, float]]
) -> pd.DataFrame:
    """Menghitung jarak deviasi ternormalisasi dari batas normal [low, high]."""
    out = df.copy()
    dev_cols: list[str] = []

    for param, (low, high) in bounds.items():
        width = high - low
        col_name = f"dev_{param}"
        dev_cols.append(col_name)

        values = pd.to_numeric(out[param], errors="coerce")
        dist_below = (low - values).clip(lower=0.0)
        dist_above = (values - high).clip(lower=0.0)
        # Nilai yang tidak diukur (NaN) dianggap tidak menyumbang deviasi (0.0)
        out[col_name] = ((dist_below + dist_above) / width).fillna(0.0).round(4)

    out["max_deviation_score"] = out[dev_cols].max(axis=1).round(4)
    out["total_deviation_score"] = out[dev_cols].sum(axis=1).round(4)
    return out


def _classify_row_risk(row: pd.Series) -> int:
    """Baseline pelabelan klinis Level 1-4 (CLSI GP47 + NEWS2 + Kamus RS JIH)."""
    # Level 4 (Critical-Risk / Intervensi Instan < 5 menit)
    is_critical = (
        (pd.notna(row["po2"]) and row["po2"] < 55)
        or (pd.notna(row["pco2"]) and (row["pco2"] > 60 or row["pco2"] < 20))
        or (pd.notna(row["ph"]) and (row["ph"] < 7.20 or row["ph"] > 7.60))
        or (pd.notna(row["kalium"]) and (row["kalium"] < 2.5 or row["kalium"] > 6.5))
        or (pd.notna(row["natrium"]) and (row["natrium"] < 120 or row["natrium"] > 160))
        or (pd.notna(row["troponin"]) and row["troponin"] > 0.10)
    )
    if is_critical:
        return 4

    # Level 3 (Significant-Risk / Siaga Eskalasi < 15 menit)
    is_high = (
        (pd.notna(row["glukosa"]) and (row["glukosa"] > 450 or row["glukosa"] < 50))
        or (pd.notna(row["laktat"]) and row["laktat"] > 3.0)
        or (pd.notna(row["trombosit"]) and row["trombosit"] < 20000)
        or (pd.notna(row["hemoglobin"]) and row["hemoglobin"] < 6.0)
        or (pd.notna(row["troponin"]) and row["troponin"] > 0.01)
        or (row["total_deviation_score"] >= 2.5)
    )
    if is_high:
        return 3

    # Level 2 (Perhatian Khusus: keluar dari batas normal, belum kritis/signifikan)
    if row["max_deviation_score"] > 0:
        return 2

    # Level 1 (Stabil: semua parameter terukur berada dalam batas normal)
    return 1


def assign_risk_level(df: pd.DataFrame) -> pd.DataFrame:
    """Menetapkan label target risk_level (1-4) sebelum proses imputasi missing value."""
    out = df.copy()
    out["risk_level"] = out.apply(_classify_row_risk, axis=1).astype(int)
    return out


def handle_missing_values(
    df: pd.DataFrame, bounds: dict[str, tuple[float, float]]
) -> pd.DataFrame:
    """Menangani NaN dengan Clinical Reference-Midpoint Imputation + Missingness Indicator."""
    out = df.copy()
    for param, (low, high) in bounds.items():
        midpoint = (low + high) / 2.0
        values = pd.to_numeric(out[param], errors="coerce")
        # Penanda biner apakah tes memang diperintahkan dokter pada episode ini
        out[f"is_measured_{param}"] = values.notna().astype(int)
        # Nilai yang tidak dites diisi titik tengah rentang normal agar tidak memicu alarm palsu
        out[param] = values.fillna(midpoint)

    if "avg_turnaround_minutes" in out.columns:
        median_tat = out["avg_turnaround_minutes"].median()
        out["avg_turnaround_minutes"] = out["avg_turnaround_minutes"].fillna(median_tat)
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


def run_preprocessing_pipeline(
    input_csv: str | None = None, output_csv: str | None = None
) -> pd.DataFrame:
    """Menjalankan seluruh rangkaian preprocessing Tahap 2 secara berurutan."""
    in_path = input_csv or (PROCESSED_DATA_DIR / "mimic_demo_features_wide.csv")
    out_path = output_csv or (PROCESSED_DATA_DIR / "mimic_demo_ready_ml.csv")

    raw_df = pd.read_csv(in_path)
    bounds = build_normal_bounds()

    # Urutan wajib: 1. Samakan satuan -> 2. Deviasi & Label -> 3. Imputasi NaN -> 4. Encoding
    step1 = standardize_units(raw_df)
    step2 = add_deviation_features(step1, bounds)
    step3 = assign_risk_level(step2)
    step4 = handle_missing_values(step3, bounds)
    ready_df = encode_categorical_features(step4)

    ready_df.to_csv(out_path, index=False)
    return ready_df

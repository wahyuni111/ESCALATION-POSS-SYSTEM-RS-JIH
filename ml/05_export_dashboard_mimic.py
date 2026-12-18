"""Tahap 5: Mengekstrak kasus pasien nyata MIMIC-IV Demo beserta diagnosis ICD asli,
lalu memprediksi Risk Level 1-4 menggunakan model ML terlatih (HistGradientBoosting)
untuk dikonsumsi oleh Backend Golang & Dashboard Perawat.

Cara menjalankan dari root e:\\JIH:
    python ml/05_export_dashboard_mimic.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ML_DIR = Path(__file__).resolve().parent
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

import pandas as pd  # noqa: E402

from src.config import DATA_DIR, PROCESSED_DATA_DIR  # noqa: E402
from src.mimic_loader import resolve_mimic_dir  # noqa: E402
from src.preprocessing import LAB_PARAMS  # noqa: E402
from src.predictor import RiskPredictorService  # noqa: E402

# 8 pasien MIMIC-IV Demo terpilih yang tersebar pada Level 1-4 & Shift Pagi/Sore/Malam
SELECTED_SPECS: list[dict[str, Any]] = [
    {
        "subject_id": 10000032,
        "target_param": "kalium",
        "shift_contains": "Sore",
        "nurse": "Ns. Uji Prihatiningsih, S.Kep",
        "doctor": "dr. H. Prasetyo, Sp.JP, FIHA",
        "doctor_status": "Sedang Tindakan Operasi",
        "room_label": "Unit Transplantasi (Bed 02)",
    },
    {
        "subject_id": 10002428,
        "target_param": "pco2",
        "shift_contains": "Pagi",
        "nurse": "Ns. Vita Anggis, S.Kep., Ners",
        "doctor": "dr. Cempaka, Sp.P",
        "doctor_status": "Sedang Tindakan Operasi",
        "room_label": "Unit Medicine (ICU/Respirasi 01)",
    },
    {
        "subject_id": 10002495,
        "target_param": "troponin",
        "shift_contains": "Malam",
        "nurse": "Ns. Tri Harningsih, S.Kep., Ns",
        "doctor": "dr. H. Prasetyo, Sp.JP, FIHA",
        "doctor_status": "Visite Ruang Lain",
        "room_label": "Unit Kardiologi (Bed CCU 04)",
    },
    {
        "subject_id": 10014354,
        "target_param": "glukosa",
        "shift_contains": "Pagi",
        "nurse": "Ns. Diah Kartika, AMK",
        "doctor": "dr. Pugud, Sp.PD",
        "doctor_status": "Visite Ruang Lain",
        "room_label": "Unit Kardiologi (Bed 07)",
    },
    {
        "subject_id": 10015860,
        "target_param": "glukosa",
        "shift_contains": "Sore",
        "nurse": "Ns. Shinta Pramudya, S.Kep., Ns",
        "doctor": "dr. Pugud, Sp.PD",
        "doctor_status": "Sedang Melayani Poli",
        "room_label": "Unit Medicine (Bed 11)",
    },
    {
        "subject_id": 10004235,
        "target_param": "trombosit",
        "shift_contains": "Malam",
        "nurse": "Ns. Tri Harningsih, S.Kep., Ns",
        "doctor": "dr. Nadia, Sp.PD",
        "doctor_status": "Visite Ruang Lain",
        "room_label": "Unit Medicine (Bed Sepsis 03)",
    },
    {
        "subject_id": 10001725,
        "target_param": "glukosa",
        "shift_contains": "Sore",
        "nurse": "Ns. Uji Prihatiningsih, S.Kep",
        "doctor": "dr. Ghea, Sp.PD",
        "doctor_status": "Tersedia di Tempat",
        "room_label": "Unit Med/Surg/GYN (Bed 05)",
    },
    {
        "subject_id": 10001217,
        "target_param": "kalium",
        "shift_contains": "Pagi",
        "nurse": "Ns. Diah Kartika, AMK",
        "doctor": "dr. Ghea, Sp.PD",
        "doctor_status": "Tersedia di Tempat",
        "room_label": "Unit Medicine (Bed 09)",
    },
]

UNIT_DISPLAY = {
    "po2": "mm Hg",
    "pco2": "mm Hg",
    "ph": "pH",
    "kalium": "mEq/L",
    "natrium": "mmol/L",
    "glukosa": "mg/dL",
    "laktat": "mmol/L",
    "trombosit": "/uL",
    "hemoglobin": "g/dL",
    "troponin": "ng/mL",
}

PARAM_DISPLAY = {
    "po2": "PO2",
    "pco2": "PCO2",
    "ph": "pH Darah",
    "kalium": "Kalium",
    "natrium": "Natrium",
    "glukosa": "Glukosa Sewaktu",
    "laktat": "Laktat",
    "trombosit": "Trombosit",
    "hemoglobin": "Hemoglobin",
    "troponin": "Troponin T",
}


def build_urgent_action_text(
    param_display: str,
    val_display: str,
    unit_str: str,
    risk_level: int,
    diagnosis_title: str,
    pred_urgent_action: str,
) -> str:
    """Sesuaikan ringkasan tindakan darurat dengan nilai lab aktual MIMIC-IV dan level risiko ML."""
    reading = f"{param_display} {val_display} {unit_str}".strip()
    if risk_level >= 4:
        return (
            f"Nilai kritis terdeteksi: {reading} pada kasus {diagnosis_title}. "
            "Lakukan stabilisasi segera dan aktifkan eskalasi SBAR ke DPJP."
        )
    if risk_level == 3:
        return (
            f"Siaga klinis: {reading} memerlukan pengawasan ketat ({diagnosis_title}). "
            "Lapor DPJP dan siapkan protokol eskalasi (< 15 menit)."
        )
    if risk_level == 2:
        return (
            f"Evaluasi deviasi lab: {reading} di luar rentang rujukan ({diagnosis_title}). "
            "Observasi ulang dan konfirmasi DPJP (< 60 menit)."
        )
    return pred_urgent_action


def pick_episode_row(merged_df: pd.DataFrame, spec: dict[str, Any]) -> pd.Series:
    """Memilih satu episode nyata MIMIC-IV yang sesuai kriteria pasien, tes, dan shift."""
    sid = spec["subject_id"]
    param = spec["target_param"]
    shift_part = spec["shift_contains"]

    sub = merged_df[
        (merged_df["subject_id"] == sid)
        & (merged_df[f"is_measured_{param}"] == 1)
        & (merged_df["shift_jaga"].str.contains(shift_part, na=False))
    ]
    if sub.empty:
        sub = merged_df[(merged_df["subject_id"] == sid) & (merged_df[f"is_measured_{param}"] == 1)]

    # Prioritaskan episode dengan level paling representatif / deviasi tertinggi (atau level 1 untuk stabil)
    sort_col = "max_deviation_score" if "max_deviation_score" in sub.columns else "measured_param_count"
    if sid == 10001217:
        sub = sub.sort_values(["risk_level", sort_col], ascending=[True, True])
    elif sid == 10001725:
        sub_l2 = sub[sub["risk_level"] == 2]
        sub = (sub_l2 if not sub_l2.empty else sub).sort_values("glukosa", ascending=False)
    else:
        sub = sub.sort_values(["risk_level", sort_col], ascending=[False, False])
    return sub.iloc[0]


def main() -> None:
    mimic_dir = resolve_mimic_dir()
    hosp = mimic_dir / "hosp"

    ready_df = pd.read_csv(PROCESSED_DATA_DIR / "mimic_demo_ready_ml.csv")
    long_df = pd.read_csv(PROCESSED_DATA_DIR / "mimic_demo_lab_long.csv")

    diag = pd.read_csv(hosp / "diagnoses_icd.csv.gz")
    d_diag = pd.read_csv(hosp / "d_icd_diagnoses.csv.gz")
    main_diag = (
        diag[diag["seq_num"] == 1]
        .merge(d_diag, on=["icd_code", "icd_version"], how="left")
        .drop_duplicates("hadm_id")[["hadm_id", "icd_code", "long_title"]]
    )

    trans = pd.read_csv(hosp / "transfers.csv.gz")
    units = (
        trans[trans["careunit"].notna() & (trans["eventtype"] != "discharge")][["hadm_id", "careunit"]]
        .drop_duplicates("hadm_id")
    )

    merged_df = ready_df.merge(main_diag, on="hadm_id", how="left").merge(units, on="hadm_id", how="left")
    predictor = RiskPredictorService()

    rooms_out: list[dict[str, Any]] = []
    labs_out: list[dict[str, Any]] = []

    for idx, spec in enumerate(SELECTED_SPECS, start=1):
        row = pick_episode_row(merged_df, spec)
        sid = int(row["subject_id"])
        hadm_id = int(row["hadm_id"])
        target_param = spec["target_param"]

        # Ambil seluruh nilai lab terukur aktual pada episode tersebut untuk dikirim ke Model ML
        measured_labs = {
            p: round(float(row[p]), 4)
            for p in LAB_PARAMS
            if int(row[f"is_measured_{p}"]) == 1
        }

        # Cari baris long mentah terdekat untuk mendapatkan jam charttime riil & ref_range
        ep_start = pd.to_datetime(row["episode_window"])
        ep_end = ep_start + pd.Timedelta(hours=4)
        long_ep = long_df[
            (long_df["subject_id"] == sid)
            & (long_df["hadm_id"] == hadm_id)
            & (long_df["param_key"] == target_param)
        ].copy()
        long_ep["charttime_dt"] = pd.to_datetime(long_ep["charttime"], errors="coerce")
        in_win = long_ep[(long_ep["charttime_dt"] >= ep_start) & (long_ep["charttime_dt"] < ep_end)]
        sample_long = (in_win if not in_win.empty else long_ep).iloc[0]

        chart_dt = pd.to_datetime(sample_long["charttime"])
        reported_at = chart_dt.strftime("%d/%m/%Y %H:%M:%S")
        jam_temu = chart_dt.strftime("%H:%M")

        val_raw = float(row[target_param])
        val_display = (
            f"{int(round(val_raw)):,}".replace(",", ".")
            if target_param == "trombosit"
            else (f"{val_raw:.2f}" if target_param in {"ph", "troponin", "kalium", "laktat"} else f"{val_raw:.1f}")
        )
        unit_str = UNIT_DISPLAY[target_param]
        ref_str = f"{sample_long['ref_range_lower']} - {sample_long['ref_range_upper']} {sample_long['valueuom']}"

        # Prediksi Risk Level secara langsung memakai HistGradientBoosting (Tuned)
        pred = predictor.predict(
            {
                "pemeriksaan": PARAM_DISPLAY[target_param],
                "hasil": str(val_raw),
                "satuan": unit_str,
                "lab_values": measured_labs,
                "anchor_age": int(row["anchor_age"]),
                "gender": str(row["gender"]),
                "shift": str(row["shift_jaga"]),
            }
        )

        risk_level = int(pred["predicted_risk_level"])
        gender_id = "P" if str(row["gender"]) == "F" else "L"
        icd_code = str(row.get("icd_code") or "-")
        diagnosis_title = str(row.get("long_title") or "Diagnosis MIMIC-IV")
        careunit = str(row.get("careunit") or "Unit Rawat Inap")
        flag_str = "**" if risk_level >= 3 else ("*" if risk_level == 2 else "Normal")
        urgent_action_text = build_urgent_action_text(
            PARAM_DISPLAY[target_param],
            val_display,
            unit_str,
            risk_level,
            diagnosis_title,
            pred["recommended_urgent_action"],
        )

        room_id = f"mimic-{sid}-{hadm_id}"
        no_lab = f"MIMIC-LAB-{hadm_id}"
        patient_label = f"Pasien #{sid}"

        rooms_out.append(
            {
                "id": room_id,
                "roomNumber": spec["room_label"],
                "wardName": f"MIMIC-IV: {careunit}",
                "patientInitials": patient_label,
                "ageGender": f"{int(row['anchor_age'])} th / {gender_id}",
                "rmNumber": str(sid),
                "episodeNumber": str(hadm_id),
                "noLab": no_lab,
                "layananPanel": f"MIMIC-IV {sample_long['category']} ({careunit})",
                "currentDiagnosis": f"{diagnosis_title} (ICD: {icd_code})",
                "scenarioId": pred["recommended_scenario_id"],
                "riskLevel": risk_level,
                "criticalFlag": f"{PARAM_DISPLAY[target_param]} {val_display} {unit_str} ({flag_str}) • {sample_long['label']}",
                "urgentActionNeeded": urgent_action_text,
                "doctorInCharge": spec["doctor"],
                "doctorStatus": spec["doctor_status"],
                "independentActionAllowed": pred["recommended_independent_action"],
                "timeElapsedMinutes": max(2, min(25, int(round(float(row["avg_turnaround_minutes"]) / 10)) + idx)),
                "reportedAt": reported_at,
                "nurseReceiver": spec["nurse"],
                "assignedNurse": spec["nurse"],
                "mlModelUsed": pred["model_name"],
                "mlConfidence": pred["confidence"],
                "inferenceSource": "ml-python-api",
            }
        )

        labs_out.append(
            {
                "id": f"lab-mimic-{idx:02d}",
                "no": idx,
                "rm": str(sid),
                "eps": str(hadm_id),
                "patientRoomId": room_id,
                "patientName": f"{patient_label} ({int(row['anchor_age'])} th / {gender_id})",
                "roomNumber": spec["room_label"],
                "wardName": f"MIMIC-IV: {careunit}",
                "noLab": no_lab,
                "layanan": f"MIMIC-IV {sample_long['category']} ({careunit})",
                "flagKritis": flag_str,
                "pemeriksaan": PARAM_DISPLAY[target_param],
                "hasil": val_display,
                "satuan": unit_str,
                "referenceRange": ref_str,
                "jamTemu": jam_temu,
                "jamDilapor": reported_at,
                "dilaporOleh": "MIMIC-IV LIS Stream",
                "terimaOleh": spec["nurse"].split(",")[0],
                "namaPerawat": spec["nurse"],
                "dokter": spec["doctor"],
                "riskLevel": risk_level,
                "isCritical": risk_level >= 3,
                "clinicalNote": f"Data riil MIMIC-IV Demo (Subject {sid}, Admission {hadm_id}). Diagnosis ICD: {diagnosis_title}.",
                "urgentActionNeeded": urgent_action_text,
                "independentActionAllowed": pred["recommended_independent_action"],
                "status": "Terkirim ke Bangsal",
                "mlModelUsed": pred["model_name"],
                "mlConfidence": pred["confidence"],
                "inferenceSource": "ml-python-api",
            }
        )

    out_path = DATA_DIR / "datasets" / "mimic_dashboard_cases.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as handle:
        json.dump(
            {
                "source": "MIMIC-IV Clinical Database Demo v2.2 (DOI: 10.13026/dp1f-ex47)",
                "model": predictor.model_name,
                "rooms": rooms_out,
                "labRecords": labs_out,
            },
            handle,
            indent=2,
            ensure_ascii=False,
        )

    print(f"Berhasil mengekspor {len(rooms_out)} pasien nyata MIMIC-IV + prediksi ML ke:\n  {out_path}\n")
    for r in rooms_out:
        print(
            f"- {r['patientInitials']} | {r['wardName']:28s} | L{r['riskLevel']} ({r['mlConfidence']*100:.1f}%) | "
            f"{r['reportedAt']} | {r['criticalFlag']} | Dx: {r['currentDiagnosis']}"
        )


if __name__ == "__main__":
    main()

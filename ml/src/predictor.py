"""Modul inferensi Hybrid: Model ML Luaran Klinis (.joblib) + Safety Guardrail RS JIH.

Arsitektur Hybrid:
1. Model ML (`HistGradientBoosting`) memprediksi probabilitas & level risiko luaran klinis
   nyata pasien (ICU/mortalitas/kompleksitas rawat) dari pola multivariat lab & demografi.
2. Safety Guardrail RS JIH / CLSI GP47 mengevaluasi ambang nilai lab kritis secara terpisah
   agar kasus mengancam nyawa tidak pernah mengalami under-triage.
3. Keputusan final = `max(ml_outcome_level, guardrail_level)` dengan audit transparan
   (`decision_source`: `ml-early-escalation`, `rs-jih-safety-guardrail`, atau `ml-and-guardrail-concordant`).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from .config import DATA_DIR, SHIFT_DEFINITIONS
from .modeling import ARCHITECTURE_MODE, ARTIFACTS_DIR
from .preprocessing import (
    CLINICAL_OUTCOME_TARGET_DEFINITION,
    LAB_PARAMS,
    build_normal_bounds,
    encode_categorical_features,
    evaluate_rs_jih_guardrail,
)

MODEL_PATH = ARTIFACTS_DIR / "risk_classifier.joblib"
CV_REPORT_PATH = ARTIFACTS_DIR / "cv_tuning_report.json"
SEED_PATH = DATA_DIR / "datasets" / "top10_kritis_seed.json"

# Pemetaan kata kunci nama pemeriksaan LIS RS JIH -> nama fitur model ML
PARAM_ALIAS_MAP: dict[str, str] = {
    "po2": "po2",
    "pco2": "pco2",
    "ph": "ph",
    "kalium": "kalium",
    "potassium": "kalium",
    "natrium": "natrium",
    "sodium": "natrium",
    "glukosa": "glukosa",
    "glucose": "glukosa",
    "gds": "glukosa",
    "laktat": "laktat",
    "lactate": "laktat",
    "trombosit": "trombosit",
    "platelet": "trombosit",
    "hemoglobin": "hemoglobin",
    "hb": "hemoglobin",
    "troponin": "troponin",
}

# Pemetaan parameter klinis ke skenario panduan RS JIH
PARAM_TO_SCENARIO: dict[str, str] = {
    "kalium": "sc-01",
    "troponin": "sc-01",
    "trombosit": "sc-01",
    "hemoglobin": "sc-01",
    "glukosa": "sc-02",
    "po2": "sc-03",
    "pco2": "sc-03",
    "ph": "sc-03",
    "natrium": "sc-04",
    "laktat": "sc-04",
}

SLA_BY_LEVEL: dict[int, str] = {
    4: "Segera (< 5 Menit)",
    3: "Siaga (< 15 Menit)",
    2: "Evaluasi (< 60 Menit)",
    1: "Rutin Per Shift (8 Jam)",
}


def parse_numeric_result(raw_value: Any) -> float | None:
    """Mengambil nilai float bersih dari teks hasil lab (misal '> 130.0' -> 130.0)."""
    if raw_value is None:
        return None
    if isinstance(raw_value, (int, float)):
        return None if np.isnan(float(raw_value)) else float(raw_value)

    text = str(raw_value).strip().replace(",", ".")
    match = re.search(r"-?\d+(?:\.\d+)?", text)
    if not match:
        return None
    return float(match.group(0))


def normalize_param_key(pemeriksaan: str) -> str | None:
    """Mencocokkan nama pemeriksaan RS JIH ke salah satu dari 10 kunci parameter model."""
    lower = pemeriksaan.lower().strip()
    for alias, param_key in PARAM_ALIAS_MAP.items():
        if re.search(rf"\b{re.escape(alias)}\b", lower) or alias in lower:
            return param_key
    return None


def standardize_unit_value(param_key: str, value: float, unit: str) -> float:
    """Menyamakan satuan input LIS ke skala latihan model (Trombosit dalam /uL)."""
    if param_key == "trombosit":
        unit_lower = (unit or "").lower()
        # Jika input memakai K/uL atau 10^3/uL (misal '16'), konversi ke /uL ('16000')
        if "10^3" in unit_lower or "k/ul" in unit_lower or value < 2000:
            return value * 1000.0
    return value


def resolve_shift_key(shift_text: str) -> str:
    """Mengonversi teks shift header ke kunci 'pagi' | 'sore' | 'malam'."""
    lower = (shift_text or "").lower()
    if "pagi" in lower:
        return "pagi"
    if "malam" in lower:
        return "malam"
    return "sore"


class RiskPredictorService:
    """Layanan inferensi Hybrid singleton: Model ML Luaran Klinis + Safety Guardrail RS JIH."""

    def __init__(self, model_path: Path = MODEL_PATH) -> None:
        bundle = joblib.load(model_path)
        self.model = bundle["model"]
        self.model_name: str = bundle.get("model_name", "HistGradientBoosting")
        self.feature_columns: list[str] = bundle["feature_columns"]
        self.risk_labels: list[int] = [int(x) for x in bundle.get("risk_labels", [1, 2, 3, 4])]
        self.architecture_mode: str = bundle.get("architecture_mode", ARCHITECTURE_MODE)
        self.target_definition: dict[str, Any] = bundle.get(
            "target_definition", CLINICAL_OUTCOME_TARGET_DEFINITION
        )
        self._use_native_nan: bool = (
            bundle.get("missing_value_strategy") == "native_nan_with_missingness_indicators"
        )
        self.normal_bounds = build_normal_bounds()
        self.seed_actions = self._load_seed_actions()
        self.cv_report = self._load_full_cv_report()
        self.cv_metrics = self._load_metrics_summary()
        # Pemanasan 1x agar request pertama dari Backend Golang langsung cepat (< 50 ms)
        self.predict({"pemeriksaan": "Kalium", "hasil": "4.2", "satuan": "mmol/L"})

    @staticmethod
    def _load_seed_actions() -> list[dict[str, Any]]:
        if not SEED_PATH.exists():
            return []
        with SEED_PATH.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    @staticmethod
    def _load_full_cv_report() -> dict[str, Any]:
        if not CV_REPORT_PATH.exists():
            return {}
        with CV_REPORT_PATH.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    def _load_metrics_summary(self) -> dict[str, Any]:
        holdout = self.cv_report.get("holdout_comparison", []) if self.cv_report else []
        return holdout[-1] if holdout else {}

    def _find_sop_guidance(self, param_key: str | None, risk_level: int) -> dict[str, str]:
        if risk_level == 1:
            return {
                "scenario_id": "sc-06",
                "urgent_action": "Monitoring Rutin Terjadwal Tiap 8 Jam per Shift",
                "independent_action": "Diizinkan Mandiri: Observasi tanda vital berkala & dokumentasi catatan medis.",
            }

        scenario_id = PARAM_TO_SCENARIO.get(param_key or "", "sc-01" if risk_level == 4 else "sc-05")
        if param_key:
            for item in self.seed_actions:
                if param_key in item.get("pemeriksaan", "").lower():
                    return {
                        "scenario_id": scenario_id,
                        "urgent_action": item.get("pelaporanSbar", ""),
                        "independent_action": f"Diizinkan Mandiri: {item.get('tindakanMandiri', '')}",
                    }

        return {
            "scenario_id": scenario_id,
            "urgent_action": "Evaluasi klinis segera dan eskalasi komunikasi SBAR ke DPJP.",
            "independent_action": "Diizinkan Mandiri: Monitoring hemodinamik ketat & aktivasi protokol eskalasi bangsal.",
        }

    def predict(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Memprediksi Risk Level 1-4 dengan fusi Hybrid (ML Outcome Klinis + Safety Guardrail RS JIH)."""
        lab_values: dict[str, float] = {}

        # 1. Baca dict lab_values eksplisit bila dikirim klien
        raw_dict = payload.get("lab_values")
        if isinstance(raw_dict, dict):
            for k, v in raw_dict.items():
                key = normalize_param_key(str(k))
                val = parse_numeric_result(v)
                if key and val is not None:
                    lab_values[key] = standardize_unit_value(key, val, "")

        # 2. Baca format single-entry dari formulir LIS RS JIH (pemeriksaan + hasil + satuan)
        pemeriksaan = str(payload.get("pemeriksaan", "")).strip()
        hasil_raw = payload.get("hasil")
        satuan = str(payload.get("satuan", "")).strip()

        primary_param: str | None = normalize_param_key(pemeriksaan) if pemeriksaan else None
        if primary_param and hasil_raw is not None:
            parsed_val = parse_numeric_result(hasil_raw)
            if parsed_val is not None:
                lab_values[primary_param] = standardize_unit_value(primary_param, parsed_val, satuan)

        if not primary_param and lab_values:
            primary_param = next(iter(lab_values.keys()))

        age = int(payload.get("anchor_age") or payload.get("age") or 55)
        gender_raw = str(payload.get("gender", "M")).upper()
        gender = "F" if gender_raw.startswith("F") or gender_raw.startswith("P") else "M"
        shift_key = resolve_shift_key(str(payload.get("shift") or payload.get("shift_jaga") or "sore"))

        row_dict: dict[str, Any] = {
            "anchor_age": age,
            "gender": gender,
            "shift_jaga": SHIFT_DEFINITIONS.get(shift_key, SHIFT_DEFINITIONS["sore"]),
            "measured_param_count": sum(1 for p in LAB_PARAMS if p in lab_values),
        }
        for param, (low, high) in self.normal_bounds.items():
            if param in lab_values and lab_values[param] is not None:
                row_dict[param] = float(lab_values[param])
                row_dict[f"is_measured_{param}"] = 1
            else:
                # Model hybrid baru mempertahankan NaN alami; bundle lama fallback ke titik tengah normal
                row_dict[param] = np.nan if self._use_native_nan else (low + high) / 2.0
                row_dict[f"is_measured_{param}"] = 0

        row_df = encode_categorical_features(pd.DataFrame([row_dict]))[self.feature_columns]

        # 3. Inferensi Model ML (prediksi luaran klinis nyata: ICU / mortalitas / kompleksitas rawat)
        ml_outcome_level = int(self.model.predict(row_df)[0])
        proba_values = self.model.predict_proba(row_df)[0]
        class_order = [int(c) for c in self.model.classes_]
        probabilities = {
            str(cls): round(float(prob), 4)
            for cls, prob in zip(class_order, proba_values)
        }
        confidence = round(float(max(proba_values)), 4)
        high_risk_probability = round(
            float(probabilities.get("3", 0.0) + probabilities.get("4", 0.0)), 4
        )

        # 4. Lapisan Safety Guardrail RS JIH / CLSI GP47 (mencegah under-triage nilai kritis ekstrem)
        guardrail = evaluate_rs_jih_guardrail(lab_values, self.normal_bounds)
        guardrail_level = int(guardrail["guardrail_level"])
        guardrail_triggers: list[str] = guardrail["triggered_rules"]

        # 5. Fusi Keputusan Hybrid (Safety-First)
        predicted_level = max(ml_outcome_level, guardrail_level)
        if ml_outcome_level > guardrail_level:
            decision_source = "ml-early-escalation"
        elif guardrail_level > ml_outcome_level:
            decision_source = "rs-jih-safety-guardrail"
        else:
            decision_source = "ml-and-guardrail-concordant"

        guidance = self._find_sop_guidance(primary_param, predicted_level)
        if predicted_level == 2 and guidance["scenario_id"] in {"sc-01", "sc-03"}:
            guidance["scenario_id"] = "sc-05"

        return {
            "success": True,
            "model_name": self.model_name,
            "architecture_mode": self.architecture_mode,
            "predicted_risk_level": predicted_level,
            "ml_outcome_level": ml_outcome_level,
            "guardrail_level": guardrail_level,
            "decision_source": decision_source,
            "guardrail_triggers": guardrail_triggers,
            "confidence": confidence,
            "high_risk_probability": high_risk_probability,
            "probabilities": probabilities,
            "detected_param": primary_param or "umum",
            "parsed_lab_values": lab_values,
            "recommended_scenario_id": guidance["scenario_id"],
            "sla_target": SLA_BY_LEVEL.get(predicted_level, "Evaluasi (< 60 Menit)"),
            "recommended_urgent_action": guidance["urgent_action"],
            "recommended_independent_action": guidance["independent_action"],
        }

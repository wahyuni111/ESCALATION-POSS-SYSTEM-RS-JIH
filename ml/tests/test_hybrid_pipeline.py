"""Unit & integration tests untuk Pipeline ML Hybrid (Target Outcome Klinis + Safety Guardrail RS JIH).

Menguji seluruh tahap (Tahap 1 s.d. Tahap 5) memakai tabel sintetis berformat MIMIC-IV
agar kualitas metodologi dan kompatibilitas kontrak API dapat diverifikasi tanpa dataset mentah.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ML_DIR = Path(__file__).resolve().parents[1]
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

from src.mimic_loader import build_episode_feature_table, extract_target_lab_events  # noqa: E402
from src.modeling import (  # noqa: E402
    ARCHITECTURE_MODE,
    FEATURE_COLS,
    RISK_LABELS,
    build_single_sample_row,
    split_by_patient,
    train_and_compare_models,
)
from src.predictor import RiskPredictorService  # noqa: E402
from src.preprocessing import (  # noqa: E402
    LAB_PARAMS,
    assign_clinical_outcome_risk,
    build_normal_bounds,
    encode_categorical_features,
    evaluate_rs_jih_guardrail,
    handle_missing_values,
    standardize_units,
)
from src.tuning import run_five_fold_cv, save_tuning_report, tune_best_model  # noqa: E402


def _make_synthetic_mimic_tables(n_patients: int = 60, seed: int = 42) -> dict[str, pd.DataFrame]:
    """Membangun tabel sintetis dengan skema identik MIMIC-IV (hosp/ + icu/) across Level 1-4."""
    rng = np.random.default_rng(seed)

    d_labitems = pd.DataFrame(
        [
            {"itemid": 50821, "label": "pO2", "fluid": "Blood", "category": "Blood Gas"},
            {"itemid": 50818, "label": "pCO2", "fluid": "Blood", "category": "Blood Gas"},
            {"itemid": 50820, "label": "pH", "fluid": "Blood", "category": "Blood Gas"},
            {"itemid": 50971, "label": "Potassium", "fluid": "Blood", "category": "Chemistry"},
            {"itemid": 50983, "label": "Sodium", "fluid": "Blood", "category": "Chemistry"},
            {"itemid": 50931, "label": "Glucose", "fluid": "Blood", "category": "Chemistry"},
            {"itemid": 50813, "label": "Lactate", "fluid": "Blood", "category": "Blood Gas"},
            {"itemid": 51265, "label": "Platelet Count", "fluid": "Blood", "category": "Hematology"},
            {"itemid": 51222, "label": "Hemoglobin", "fluid": "Blood", "category": "Hematology"},
            {"itemid": 51003, "label": "Troponin T", "fluid": "Blood", "category": "Chemistry"},
        ]
    )

    patients_rows = []
    admissions_rows = []
    icustays_rows = []
    lab_rows = []

    base_time = pd.Timestamp("2180-05-01 08:00:00")

    for i in range(n_patients):
        sid = 100000 + i
        hadm = 200000 + i
        # Bagi pasien merata ke 4 profil luaran klinis nyata (15 pasien per profil)
        tier = (i % 4) + 1
        age = int(rng.integers(30 + tier * 8, 55 + tier * 9))
        gender = "F" if i % 2 == 0 else "M"
        patients_rows.append({"subject_id": sid, "gender": gender, "anchor_age": age})

        admit_t = base_time + pd.Timedelta(days=i)
        if tier == 4:
            los_days = float(rng.uniform(2.0, 12.0))
            disch_t = admit_t + pd.Timedelta(days=los_days)
            death_t = disch_t
            expire = 1
            disch_loc = "DIED"
            icustays_rows.append(
                {
                    "subject_id": sid,
                    "hadm_id": hadm,
                    "stay_id": 300000 + i,
                    "intime": admit_t + pd.Timedelta(hours=2),
                    "outtime": disch_t,
                }
            )
        elif tier == 3:
            los_days = float(rng.uniform(3.0, 10.0))
            disch_t = admit_t + pd.Timedelta(days=los_days)
            death_t = pd.NaT
            expire = 0
            disch_loc = "HOME HEALTH CARE"
            icustays_rows.append(
                {
                    "subject_id": sid,
                    "hadm_id": hadm,
                    "stay_id": 300000 + i,
                    "intime": admit_t + pd.Timedelta(hours=1),
                    "outtime": admit_t + pd.Timedelta(hours=36),
                }
            )
        elif tier == 2:
            los_days = float(rng.uniform(6.0, 12.0))
            disch_t = admit_t + pd.Timedelta(days=los_days)
            death_t = pd.NaT
            expire = 0
            disch_loc = "SKILLED NURSING FACILITY"
        else:
            los_days = float(rng.uniform(1.0, 3.5))
            disch_t = admit_t + pd.Timedelta(days=los_days)
            death_t = pd.NaT
            expire = 0
            disch_loc = "HOME"

        admissions_rows.append(
            {
                "subject_id": sid,
                "hadm_id": hadm,
                "admittime": admit_t,
                "dischtime": disch_t,
                "deathtime": death_t,
                "admission_location": "EMERGENCY ROOM",
                "discharge_location": disch_loc,
                "hospital_expire_flag": expire,
            }
        )

        # Buat 3 episode jendela 4 jam per pasien dengan sinyal klinis korelatif + missingness realistis
        for ep in range(3):
            ct = admit_t + pd.Timedelta(hours=4 * ep + 1)
            st = ct + pd.Timedelta(minutes=35)
            # Parameter dasar yang selalu ada
            kalium_val = float(rng.normal(4.1 + 0.45 * (tier - 1), 0.35))
            natrium_val = float(rng.normal(139.0 - 2.2 * (tier - 1), 2.0))
            glukosa_val = float(rng.normal(105.0 + 40.0 * (tier - 1), 20.0))
            hb_val = float(rng.normal(13.5 - 1.2 * (tier - 1), 0.7))
            plt_val = float(max(15.0, rng.normal(260.0 - 45.0 * (tier - 1), 25.0)))  # K/uL mentah MIMIC

            measurements = [
                (50971, kalium_val, "mEq/L", 3.5, 5.1),
                (50983, natrium_val, "mEq/L", 135.0, 145.0),
                (50931, glukosa_val, "mg/dL", 70.0, 140.0),
                (51222, hb_val, "g/dL", 12.0, 16.0),
                (51265, plt_val, "K/uL", 150.0, 450.0),
            ]
            # Parameter ABG / laktat / troponin sering missing (NaN) pada kasus stabil, lebih sering diukur pada tier berat
            if tier >= 3 or rng.random() < 0.25:
                measurements.append((50813, float(max(0.5, rng.normal(1.2 + 0.9 * (tier - 1), 0.4))), "mmol/L", 0.5, 2.0))
                measurements.append((50821, float(max(35.0, rng.normal(92.0 - 11.0 * (tier - 1), 6.0))), "mm Hg", 80.0, 100.0))
                measurements.append((50818, float(max(22.0, rng.normal(38.0 + 5.0 * (tier - 1), 4.0))), "mm Hg", 35.0, 45.0))
                measurements.append((50820, float(rng.normal(7.40 - 0.05 * (tier - 1), 0.03)), "units", 7.35, 7.45))
                measurements.append((51003, float(max(0.0, rng.normal(0.01 + 0.04 * (tier - 1), 0.01))), "ng/mL", 0.0, 0.01))

            for itemid, val, uom, rlow, rhigh in measurements:
                lab_rows.append(
                    {
                        "subject_id": sid,
                        "hadm_id": hadm,
                        "itemid": itemid,
                        "charttime": ct,
                        "storetime": st,
                        "valuenum": round(val, 3),
                        "valueuom": uom,
                        "ref_range_lower": rlow,
                        "ref_range_upper": rhigh,
                        "flag": "abnormal" if (val < rlow or val > rhigh) else "",
                        "priority": "STAT" if tier >= 3 else "ROUTINE",
                    }
                )

    return {
        "d_labitems": d_labitems,
        "labevents": pd.DataFrame(lab_rows),
        "patients": pd.DataFrame(patients_rows),
        "admissions": pd.DataFrame(admissions_rows),
        "icustays": pd.DataFrame(icustays_rows),
    }


class TestHybridClinicalMLPipeline(unittest.TestCase):
    def test_worst_value_4h_aggregation_preserves_critical_spike(self) -> None:
        tables = _make_synthetic_mimic_tables(n_patients=4, seed=7)
        # Tambahkan lonjakan Kalium 6.8 dan nilai normal 5.0 pada jendela 4 jam yang sama
        sample_lab = tables["labevents"].iloc[0].to_dict()
        win_start = pd.Timestamp("2180-05-01 08:15:00")
        spike_rows = pd.DataFrame(
            [
                {**sample_lab, "subject_id": 100000, "hadm_id": 200000, "itemid": 50971, "charttime": win_start, "valuenum": 5.0},
                {**sample_lab, "subject_id": 100000, "hadm_id": 200000, "itemid": 50971, "charttime": win_start + pd.Timedelta(minutes=45), "valuenum": 6.8},
            ]
        )
        tables["labevents"] = pd.concat([tables["labevents"], spike_rows], ignore_index=True)

        events_df = extract_target_lab_events(tables)
        wide_df = build_episode_feature_table(events_df, icustays_df=tables["icustays"])
        row = wide_df[
            (wide_df["subject_id"] == 100000)
            & (wide_df["episode_window"] == pd.Timestamp("2180-05-01 08:00:00"))
        ].iloc[0]

        # Harus mempertahankan 6.8 (worst value), bukan dirata-ratakan menjadi 5.9
        self.assertAlmostEqual(float(row["kalium"]), 6.8, places=3)

    def test_target_is_strictly_non_rule_based_on_lab_values(self) -> None:
        base = pd.DataFrame(
            [
                # Pasien pulang stabil non-ICU singkat -> HARUS Level 1 meski labnya diubah ekstrem
                {
                    "subject_id": 1,
                    "hadm_id": 10,
                    "hospital_expire_flag": 0,
                    "icu_active_or_24h": 0,
                    "had_icu_stay": 0,
                    "admission_los_days": 2.0,
                    "discharge_location": "HOME",
                    "po2": 35.0,
                    "kalium": 7.5,
                    "ph": 7.05,
                },
                # Pasien meninggal di RS -> HARUS Level 4 meski labnya normal semua
                {
                    "subject_id": 2,
                    "hadm_id": 20,
                    "hospital_expire_flag": 1,
                    "icu_active_or_24h": 1,
                    "had_icu_stay": 1,
                    "admission_los_days": 4.0,
                    "discharge_location": "DIED",
                    "po2": 95.0,
                    "kalium": 4.1,
                    "ph": 7.40,
                },
                # Pasien bertahan hidup sedang di ICU -> HARUS Level 3
                {
                    "subject_id": 3,
                    "hadm_id": 30,
                    "hospital_expire_flag": 0,
                    "icu_active_or_24h": 1,
                    "had_icu_stay": 1,
                    "admission_los_days": 5.0,
                    "discharge_location": "HOME",
                    "po2": 90.0,
                    "kalium": 4.0,
                    "ph": 7.38,
                },
                # Pasien rawat panjang non-ICU -> HARUS Level 2
                {
                    "subject_id": 4,
                    "hadm_id": 40,
                    "hospital_expire_flag": 0,
                    "icu_active_or_24h": 0,
                    "had_icu_stay": 0,
                    "admission_los_days": 8.0,
                    "discharge_location": "HOME",
                    "po2": 92.0,
                    "kalium": 4.0,
                    "ph": 7.40,
                },
            ]
        )

        labeled = assign_clinical_outcome_risk(base)
        self.assertEqual(labeled["risk_level"].tolist(), [1, 4, 3, 2])

    def test_feature_cols_contain_zero_outcome_or_deviation_leakage(self) -> None:
        forbidden = {
            "risk_level",
            "hospital_expire_flag",
            "had_icu_stay",
            "in_icu_at_episode",
            "icu_within_24h",
            "icu_active_or_24h",
            "admission_los_days",
            "discharge_location",
            "hours_to_death",
            "max_deviation_score",
            "total_deviation_score",
        }
        self.assertTrue(forbidden.isdisjoint(set(FEATURE_COLS)))
        self.assertFalse(any(col.startswith("dev_") for col in FEATURE_COLS))
        self.assertEqual(len(FEATURE_COLS), 24)

    def test_end_to_end_pipeline_cv_tuning_calibration_and_hybrid_inference(self) -> None:
        tables = _make_synthetic_mimic_tables(n_patients=60, seed=42)
        events_df = extract_target_lab_events(tables)
        wide_df = build_episode_feature_table(events_df, icustays_df=tables["icustays"])

        bounds = build_normal_bounds()
        step1 = standardize_units(wide_df)
        step2 = assign_clinical_outcome_risk(step1)
        step3 = handle_missing_values(step2, bounds, impute_midpoint=False)
        ready_df = encode_categorical_features(step3)

        # 1. Pastikan NaN alami pada parameter yang jarang diukur benar-benar dipertahankan
        self.assertGreater(int(ready_df[LAB_PARAMS].isna().sum().sum()), 0)
        # Pastikan keempat level outcome terisi
        self.assertEqual(sorted(ready_df["risk_level"].unique().tolist()), RISK_LABELS)

        # 2. Pastikan patient split bebas kebocoran subject_id
        X_train, X_test, y_train, y_test = split_by_patient(ready_df)
        train_patients = set(ready_df.loc[X_train.index, "subject_id"])
        test_patients = set(ready_df.loc[X_test.index, "subject_id"])
        self.assertTrue(train_patients.isdisjoint(test_patients))

        # 3. Pastikan semua 3 model melatih & mengevaluasi dengan NaN alami + metrik probabilistik
        comp_df, models, results = train_and_compare_models(X_train, X_test, y_train, y_test)
        self.assertEqual(len(comp_df), 3)
        for name in ("Logistic Regression", "Decision Tree", "HistGradientBoosting"):
            self.assertIn(name, results)
            self.assertIsNotNone(results[name]["roc_auc_ovr_macro"])
            self.assertIsNotNone(results[name]["brier_high_risk"])
            self.assertGreaterEqual(results[name]["brier_high_risk"], 0.0)
            self.assertLessEqual(results[name]["brier_high_risk"], 1.0)

        # 4. Pastikan 5-Fold CV + RandomizedSearchCV + CalibratedClassifierCV + report JSON berjalan utuh
        cv_summary_df, fold_df = run_five_fold_cv(ready_df, n_splits=5)
        self.assertEqual(len(cv_summary_df), 3)
        self.assertIn("roc_auc_mean", cv_summary_df.columns)
        self.assertIn("brier_high_risk_mean", cv_summary_df.columns)

        tuning_result = tune_best_model(ready_df, n_iter=4, random_state=42)
        self.assertTrue(tuning_result["calibration_applied"])
        self.assertGreaterEqual(len(tuning_result["comparison_df"]), 3)

        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir)
            report_path = save_tuning_report(cv_summary_df, tuning_result, output_dir=out_dir)
            model_path = out_dir / "risk_classifier.joblib"

            self.assertTrue(model_path.exists())
            self.assertTrue(report_path.exists())

            report = json.loads(report_path.read_text(encoding="utf-8"))
            for required_key in (
                "architecture_mode",
                "target_definition",
                "calibration_applied",
                "five_fold_cv_summary",
                "best_hyperparameters",
                "best_inner_cv_macro_f1",
                "holdout_comparison",
                "selected_production_model",
            ):
                self.assertIn(required_key, report)
            self.assertEqual(report["architecture_mode"], ARCHITECTURE_MODE)
            self.assertFalse(report["target_definition"]["uses_lab_thresholds_in_target"])

            # 5. Uji layanan inferensi Hybrid (ML Outcome + RS JIH Safety Guardrail)
            predictor = RiskPredictorService(model_path=model_path)

            # Kasus A: PO2=42 & pH=7.15 WAJIB Level 4 (dijamin guardrail walau ML lebih rendah)
            crit_pred = predictor.predict(
                {"pemeriksaan": "PO2", "hasil": "42", "satuan": "mm Hg", "lab_values": {"po2": 42.0, "ph": 7.15}}
            )
            self.assertEqual(crit_pred["predicted_risk_level"], 4)
            self.assertEqual(crit_pred["guardrail_level"], 4)
            self.assertGreater(len(crit_pred["guardrail_triggers"]), 0)
            for contract_key in (
                "success",
                "model_name",
                "predicted_risk_level",
                "confidence",
                "probabilities",
                "detected_param",
                "recommended_scenario_id",
                "sla_target",
                "recommended_urgent_action",
                "recommended_independent_action",
                "ml_outcome_level",
                "guardrail_level",
                "decision_source",
                "high_risk_probability",
            ):
                self.assertIn(contract_key, crit_pred)

            # Kasus B: Uji explicit ml-early-escalation & rs-jih-safety-guardrail dengan stub deterministik
            class _StubModel:
                classes_ = np.array([1, 2, 3, 4])

                def __init__(self, forced_cls: int) -> None:
                    self._cls = forced_cls

                def predict(self, X: pd.DataFrame) -> np.ndarray:
                    return np.array([self._cls] * len(X))

                def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
                    row = np.array([0.05, 0.05, 0.05, 0.05])
                    row[self._cls - 1] = 0.85
                    return np.tile(row, (len(X), 1))

            # ML memprediksi Level 3 pada lab normal (guardrail=1) -> ml-early-escalation
            predictor.model = _StubModel(forced_cls=3)
            early_pred = predictor.predict({"pemeriksaan": "Kalium", "hasil": "4.2", "satuan": "mEq/L"})
            self.assertEqual(early_pred["ml_outcome_level"], 3)
            self.assertEqual(early_pred["guardrail_level"], 1)
            self.assertEqual(early_pred["predicted_risk_level"], 3)
            self.assertEqual(early_pred["decision_source"], "ml-early-escalation")

            # ML memprediksi Level 1 pada PO2=42 (guardrail=4) -> rs-jih-safety-guardrail menyelamatkan!
            predictor.model = _StubModel(forced_cls=1)
            saved_pred = predictor.predict({"pemeriksaan": "PO2", "hasil": "42", "satuan": "mm Hg"})
            self.assertEqual(saved_pred["ml_outcome_level"], 1)
            self.assertEqual(saved_pred["guardrail_level"], 4)
            self.assertEqual(saved_pred["predicted_risk_level"], 4)
            self.assertEqual(saved_pred["decision_source"], "rs-jih-safety-guardrail")

            # Pastikan single sample row mempertahankan NaN pada kolom yang tidak diukur
            sample_row = build_single_sample_row({"kalium": 4.2})
            self.assertEqual(int(sample_row["is_measured_kalium"].iloc[0]), 1)
            self.assertEqual(int(sample_row["is_measured_po2"].iloc[0]), 0)
            self.assertTrue(pd.isna(sample_row["po2"].iloc[0]))

    def test_rs_jih_guardrail_levels(self) -> None:
        self.assertEqual(evaluate_rs_jih_guardrail({"kalium": 4.2})["guardrail_level"], 1)
        self.assertEqual(evaluate_rs_jih_guardrail({"kalium": 5.6})["guardrail_level"], 2)
        self.assertEqual(evaluate_rs_jih_guardrail({"laktat": 4.1})["guardrail_level"], 3)
        self.assertEqual(evaluate_rs_jih_guardrail({"kalium": 6.9})["guardrail_level"], 4)


if __name__ == "__main__":
    unittest.main()

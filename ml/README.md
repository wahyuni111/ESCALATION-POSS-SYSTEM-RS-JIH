# JIH CareGuide - Modul Sains Data & Machine Learning Hybrid (`ml/`)

Folder ini berisi seluruh pipeline Sains Data secara terpisah dan modular dari aplikasi web (`frontend/`) dan server API (`backend/`).

## Arsitektur Hybrid (Non-Rule-Based Target + Safety Guardrail RS JIH)

Untuk memenuhi kaidah ilmiah Sains Data sekaligus menjaga keselamatan pasien rumah sakit, modul ini memisahkan secara tegas antara **target pelatihan ML** dan **aturan keselamatan klinis**:

1. **Target Pelatihan ML (100% Luaran Klinis Nyata, Tanpa `if-else` Nilai Lab):**
   Model dilatih memprediksi tingkat keparahan luaran klinis aktual pasien dari tabel MIMIC-IV (`hosp/admissions.csv.gz` + `icu/icustays.csv.gz` / fallback `hosp/transfers.csv.gz`), bukan meniru ambang `if-else` dari input lab:
   - **Level 4 (Critical Outcome):** Mortalitas selama perawatan rumah sakit (`hospital_expire_flag == 1`).
   - **Level 3 (High-Risk Outcome):** Bertahan hidup dengan perawatan ICU aktif atau eskalasi masuk ICU dalam <= 24 jam.
   - **Level 2 (Moderate-Risk Outcome):** Bertahan hidup tanpa ICU aktif, namun memiliki riwayat ICU pada admisi, lama rawat >= 5 hari, atau pemulangan non-rumah.
   - **Level 1 (Stable Outcome):** Bertahan hidup tanpa ICU, lama rawat < 5 hari, dan pulang stabil ke rumah (`HOME`).

2. **Anti-Leakage & Kualitas Fitur:**
   - Agregasi jendela 4 jam memakai **nilai klinis paling ekstrem (*worst value*)**, bukan rata-rata (`mean`), agar lonjakan kritis tidak teredam.
   - Split latih/uji dan 5-Fold Cross-Validation memakai **`StratifiedGroupKFold` berbasis `subject_id`** (anti-*patient leakage*).
   - Nilai `NaN` pada parameter yang tidak diperiksa dipertahankan secara alami bersama indikator `is_measured_*`: `HistGradientBoostingClassifier` memakai *native NaN split*, sedangkan model pembanding melakukan imputasi di dalam `Pipeline` per fold (anti-*imputation leakage*).
   - Evaluasi dilengkapi **`ROC-AUC (OvR Macro)`**, **`Brier Score`**, dan **Kalibrasi Probabilitas Sigmoid (`CalibratedClassifierCV`)**.

3. **Lapisan Inferensi Hybrid (`predictor.py`):**
   Saat hasil lab masuk melalui REST API (`:8000`), keputusan akhir menggabungkan:
   - Prediksi probabilistik luaran klinis dari model **`HistGradientBoosting`** (`ml_outcome_level`), dan
   - **Safety Guardrail RS JIH / CLSI GP47** (`guardrail_level`) agar hasil lab kritis ekstrem tidak pernah mengalami *under-triage*.
   - `predicted_risk_level = max(ml_outcome_level, guardrail_level)` dengan jejak transparan `decision_source` (`ml-early-escalation`, `rs-jih-safety-guardrail`, atau `ml-and-guardrail-concordant`).

## Struktur Folder
```text
ml/
├── src/
│   ├── config.py                     # Konfigurasi path, pemetaan 10 itemid MIMIC-IV, & definisi shift
│   ├── mimic_loader.py               # Tahap 1: Load hosp/ & icu/ + agregasi worst-value 4 jam + outcome
│   ├── preprocessing.py              # Tahap 2: Standardisasi satuan, target outcome nyata, & safety guardrail
│   ├── modeling.py                   # Tahap 3: Split pasien, 3 model + imputasi per-fold, ROC-AUC/Brier
│   ├── tuning.py                     # Tahap 4: 5-Fold CV, RandomizedSearchCV, & Kalibrasi Sigmoid
│   └── predictor.py                  # Tahap 5: Layanan inferensi Hybrid (ML Outcome + Guardrail RS JIH)
├── tests/
│   └── test_hybrid_pipeline.py       # Unit & integration test end-to-end (bebas dataset mentah)
├── artifacts/                        # Model terlatih (risk_classifier.joblib) & laporan evaluasi JSON
├── 01_eksplorasi_mimic_demo.ipynb    # Notebook Tahap 1 (Jupyter / VS Code)
├── 01_eksplorasi_mimic_demo.py       # Script Tahap 1 CLI
├── 02_preprocessing_labeling.ipynb   # Notebook Tahap 2 (Jupyter / VS Code)
├── 02_preprocessing_labeling.py      # Script Tahap 2 CLI
├── 03_train_classification.ipynb     # Notebook Tahap 3 (Jupyter / VS Code)
├── 03_train_classification.py        # Script Tahap 3 CLI
├── 04_cv_tuning.ipynb                # Notebook Tahap 4 (Jupyter / VS Code)
├── 04_cv_tuning.py                   # Script Tahap 4 CLI
├── 05_export_dashboard_mimic.py      # Ekspor kasus nyata MIMIC-IV ke data/datasets/mimic_dashboard_cases.json
├── api.py                            # Server HTTP REST (:8000) untuk dipanggil Backend Golang
└── requirements.txt                  # Daftar library Python yang dibutuhkan
```

## Alur Menjalankan Pipeline (Tahap 1 s.d. Tahap 4)

1. **Lokasi Dataset:**
   Salin folder `mimic-iv-clinical-database-demo-2.2` (berisi `hosp/` dan `icu/`) ke salah satu lokasi berikut:
   - `data/raw/mimic-iv-clinical-database-demo-2.2`
   - `data/mimic` atau `data/mimic-iv-clinical-database-demo-2.2`

2. **Urutan Eksekusi (macOS gunakan `python3`, Windows gunakan `python`):**
   ```bash
   python3 ml/01_eksplorasi_mimic_demo.py
   python3 ml/02_preprocessing_labeling.py
   python3 ml/03_train_classification.py
   python3 ml/04_cv_tuning.py
   ```

3. **Menjalankan Unit Test Pipeline (bisa dijalankan kapan saja tanpa dataset mentah):**
   ```bash
   python3 -m unittest discover -s ml/tests -v
   ```

4. **Keluaran yang Dihasilkan:**
   - `data/processed/mimic_demo_lab_long.csv` & `mimic_demo_features_wide.csv` (Tahap 1)
   - `data/processed/mimic_demo_ready_ml.csv` (Tahap 2, siap latih)
   - `ml/artifacts/risk_classifier.joblib` & `model_metrics.json` (Tahap 3)
   - `ml/artifacts/cv_tuning_report.json` & pembaruan `risk_classifier.joblib` (Tahap 4)

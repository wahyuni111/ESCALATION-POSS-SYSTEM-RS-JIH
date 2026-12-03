# JIH CareGuide - Modul Sains Data & Machine Learning (`ml/`)

Folder ini berisi seluruh pipeline Sains Data secara terpisah dan modular dari aplikasi web (`frontend/`) dan server API (`backend/`).

## Struktur Folder
```text
ml/
├── src/
│   ├── config.py                     # Konfigurasi path, pemetaan 10 itemid MIMIC-IV, & definisi shift
│   ├── mimic_loader.py               # Tahap 1: Load & transformasi tabel MIMIC-IV
│   ├── preprocessing.py              # Tahap 2: Samakan satuan, deviasi, label 1-4, & imputasi NaN
│   ├── modeling.py                   # Tahap 3: Split pasien, training 4 model, evaluasi, & simpan .joblib
│   ├── tuning.py                     # Tahap 4: 5-Fold Cross-Validation & Hyperparameter Tuning
│   └── predictor.py                  # Tahap 5: Layanan inferensi model terlatih + pemetaan SOP RS JIH
├── artifacts/                        # Model terlatih (risk_classifier.joblib) & metrik/laporan JSON
├── 01_eksplorasi_mimic_demo.ipynb    # Notebook Tahap 1 (Jupyter / VS Code)
├── 01_eksplorasi_mimic_demo.py       # Script Tahap 1 CLI
├── 02_preprocessing_labeling.ipynb   # Notebook Tahap 2 (Jupyter / VS Code)
├── 02_preprocessing_labeling.py      # Script Tahap 2 CLI
├── 03_train_classification.ipynb     # Notebook Tahap 3 (Jupyter / VS Code)
├── 03_train_classification.py        # Script Tahap 3 CLI
├── 04_cv_tuning.ipynb                # Notebook Tahap 4 (Jupyter / VS Code)
├── 04_cv_tuning.py                   # Script Tahap 4 CLI
├── api.py                            # Server HTTP REST (:8000) untuk dipanggil Backend Golang
└── requirements.txt                  # Daftar library Python yang dibutuhkan
```

## Alur Menjalankan Pipeline (Tahap 1 s.d. Tahap 4)

1. **Lokasi Dataset:**
   Kode otomatis mencari folder `mimic-iv-clinical-database-demo-2.2` di salah satu lokasi berikut:
   - `e:\JIH\data\mimic`
   - `e:\JIH\data\mimic-iv-clinical-database-demo-2.2`
   - `D:\SEMESTER 5\metopen\mimic-iv-clinical-database-demo-2.2`

2. **Urutan Eksekusi (Bisa Pakai `.ipynb` di Jupyter/VS Code atau `.py` di Terminal):**
   ```powershell
   python ml/01_eksplorasi_mimic_demo.py
   python ml/02_preprocessing_labeling.py
   python ml/03_train_classification.py
   python ml/04_cv_tuning.py
   ```

3. **Keluaran yang Dihasilkan:**
   - `data/processed/mimic_demo_lab_long.csv` & `mimic_demo_features_wide.csv` (Tahap 1)
   - `data/processed/mimic_demo_ready_ml.csv` (Tahap 2, siap latih)
   - `ml/artifacts/risk_classifier.joblib` & `model_metrics.json` (Tahap 3)
   - `ml/artifacts/cv_tuning_report.json` & pembaruan `risk_classifier.joblib` (Tahap 4)

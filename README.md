# JIH CareGuide - Monorepo (Clean Code Architecture)
**Clinical Decision Support for Nurses - RS JIH Purwokerto**

Arsitektur sistem ini memisahkan antarmuka web (**Frontend**), layanan API bisnis (**Backend Golang**), layanan model Sains Data (**ML Python**), dan aset data (**Data**) ke dalam direktori independen:

```text
JIH/
├── frontend/             # Antarmuka Web (React 18 + Vite + TypeScript + Tailwind)
├── backend/              # Layanan API (Golang Clean Architecture, :8080)
├── ml/                   # Pipeline MIMIC-IV, model HistGradientBoosting (.joblib), & API Prediksi (:8000)
├── data/                 # Schema Postgres/Supabase, kamus nilai rujukan, dataset seed & MIMIC-IV Demo
└── package.json          # Root runner script
```

---

## Cara Menjalankan Sistem Lengkap (3 Terminal)

Buka 3 terminal di direktori root `e:\JIH`:

1. **Terminal 1 (Layanan Model ML Python `:8000`):**
   ```powershell
   npm run ml
   ```
2. **Terminal 2 (Backend API Golang `:8080`):**
   ```powershell
   npm run backend
   ```
   Cek status integrasi: `http://localhost:8080/api/v1/health`
3. **Terminal 3 (Frontend Web React `:5173`):**
   ```powershell
   npm run dev
   ```
   Buka di peramban: `http://localhost:5173`

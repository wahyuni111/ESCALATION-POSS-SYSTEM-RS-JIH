# JIH CareGuide - Backend (Golang Clean Architecture)
**Rumah Sakit JIH Purwokerto**

Modul backend ini dibangun menggunakan bahasa **Golang** dengan standar **Clean Architecture** murni (Domain, Use Case, Repository, Delivery HTTP).

---

## 1. Struktur Modul Backend

```
backend/
├── cmd/
│   └── api/
│       └── main.go              # Entry point server HTTP (port 8080)
├── internal/
│   ├── domain/                  # Entitas inti bisnis (PatientRoom, Scenario, Guideline, LabReport, MLPredictionResult)
│   ├── mlclient/                # HTTP Client ke Python ML Inference Service (:8000)
│   ├── usecase/                 # Aturan bisnis, pemanggilan ML + Fallback Rule RS JIH
│   ├── repository/              # Akses data (In-Memory Repository / Supabase Gateway)
│   └── delivery/
│       └── http/                # REST HTTP Handlers, Routers & Middleware (CORS & Logging)
├── pkg/
│   └── response/                # Standar format JSON response helper
└── go.mod
```

---

## 2. Menjalankan Backend + Layanan ML Python

Jalankan **Layanan ML Python** terlebih dahulu agar prediksi otomatis memakai model terlatih (`HistGradientBoosting (Tuned)`), lalu jalankan server Golang:

```powershell
# Terminal 1 (Layanan ML Python di :8000)
npm run ml

# Terminal 2 (Server Golang di :8080)
npm run backend
```

*(Catatan: Jika layanan ML di port `8000` sedang mati, backend Golang tetap berjalan aman menggunakan fallback clinical rules RS JIH).*

Server Golang akan aktif di:
`http://localhost:8080`

---

## 3. Daftar Endpoint REST API

| Method | Endpoint | Deskripsi |
|---|---|---|
| `GET` | `/api/v1/health` | Health check status server + status koneksi ke ML API |
| `POST` | `/api/v1/predict` | Prediksi Risk Level (1-4), confidence, & rekomendasi SBAR via model ML |
| `GET` | `/api/v1/rooms` | Mengambil seluruh kamar pasien aktif di bangsal |
| `GET` | `/api/v1/rooms/{id}` | Mengambil data kamar pasien spesifik |
| `DELETE` | `/api/v1/rooms/{id}` | Menghapus status kamar (pasien stabil / pulang) |
| `GET` | `/api/v1/scenarios` | Mengambil katalog skenario klinis |
| `GET` | `/api/v1/guidelines?scenarioId=sc-01` | Mengambil panduan tindakan mandiri & SBAR |
| `POST` | `/api/v1/lab/dispatch` | Diseminasi nilai kritis (disertai prediksi ML otomatis) ke bangsal |
| `GET` | `/api/v1/lab/dispatch` | Rekapitulasi log pelaporan nilai kritis |

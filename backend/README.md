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
│   ├── domain/                  # Entitas inti bisnis (PatientRoom, Scenario, Guideline, LabReport)
│   ├── usecase/                 # Aturan bisnis & logika klinis (ClinicalUsecase, LabUsecase)
│   ├── repository/              # Akses data (In-Memory Repository / Supabase Gateway)
│   └── delivery/
│       └── http/                # REST HTTP Handlers, Routers & Middleware (CORS & Logging)
├── pkg/
│   └── response/                # Standar format JSON response helper
└── go.mod
```

---

## 2. Cara Menjalankan Backend di Windows

Buka terminal PowerShell pada direktori proyek:

```powershell
cd e:\JIH\backend
go run cmd/api/main.go
```

Atau dari root folder `e:\JIH`:
```powershell
npm run backend
```

Server akan aktif di:
`http://localhost:8080`

---

## 3. Daftar Endpoint REST API

| Method | Endpoint | Deskripsi |
|---|---|---|
| `GET` | `/api/v1/health` | Health check status server |
| `GET` | `/api/v1/rooms` | Mengambil seluruh kamar pasien aktif di bangsal |
| `GET` | `/api/v1/rooms/{id}` | Mengambil data kamar pasien spesifik |
| `DELETE` | `/api/v1/rooms/{id}` | Menghapus status kamar (pasien stabil / pulang) |
| `GET` | `/api/v1/scenarios` | Mengambil katalog skenario klinis |
| `GET` | `/api/v1/guidelines?scenarioId=sc-01` | Mengambil panduan tindakan mandiri & SBAR |
| `POST` | `/api/v1/lab/dispatch` | Diseminasi nilai kritis dari analis lab ke bangsal |
| `GET` | `/api/v1/lab/dispatch` | Rekapitulasi log pelaporan nilai kritis |

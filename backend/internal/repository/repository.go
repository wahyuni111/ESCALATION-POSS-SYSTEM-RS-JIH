package repository

import (
	"errors"
	"sync"

	"jih-careguide/backend/internal/domain"
)

type ClinicalRepository interface {
	GetPatientRooms() ([]domain.PatientRoom, error)
	GetPatientRoomByID(id string) (*domain.PatientRoom, error)
	SavePatientRoom(room domain.PatientRoom) error
	DeletePatientRoom(id string) error

	GetScenarios() ([]domain.Scenario, error)
	GetScenarioByID(id string) (*domain.Scenario, error)

	GetGuidelineByScenarioID(scenarioID string) (*domain.GuidelineDetail, error)

	GetLabReports() ([]domain.LabReport, error)
	SaveLabReport(report domain.LabReport) error
}

type inMemoryRepository struct {
	mu         sync.RWMutex
	rooms      map[string]domain.PatientRoom
	scenarios  map[string]domain.Scenario
	guidelines map[string]domain.GuidelineDetail
	labReports []domain.LabReport
}

func NewInMemoryRepository() ClinicalRepository {
	repo := &inMemoryRepository{
		rooms:      make(map[string]domain.PatientRoom),
		scenarios:  make(map[string]domain.Scenario),
		guidelines: make(map[string]domain.GuidelineDetail),
		labReports: make([]domain.LabReport, 0),
	}
	repo.seedInitialData()
	return repo
}

func (r *inMemoryRepository) seedInitialData() {
	// 1. Initial Rooms
	r.rooms["room-tulip-302"] = domain.PatientRoom{
		ID:                       "room-tulip-302",
		RoomNumber:               "Kamar Tulip 302",
		WardName:                 "Bangsal Tulip (Kelas VIP)",
		PatientInitials:          "Tn. S.W.",
		AgeGender:                "58 th / L",
		CurrentDiagnosis:         "Post-Op Laparatomi H+1 dengan Aritmia Ventrikel",
		ScenarioID:               "sc-01",
		RiskLevel:                domain.RiskLevelCritical,
		CriticalFlag:             "PO2 42 mm Hg (AGD Kritis Arteri) + Kalium 2.1 mEq/L",
		UrgentActionNeeded:       "Henti Jantung / Desaturasi Letal: RJP/CPR Kualitas Tinggi & NRM 15 Lpm",
		DoctorStatus:             "Sedang Tindakan Operasi",
		IndependentActionAllowed: "Diizinkan Mandiri: Lakukan Kompresi Dada (CPR) Kualitas Tinggi Segera & Aktifkan Code Blue",
		TimeElapsedMinutes:       2,
		NoLab:                    "I-LAB-202502000623",
		AssignedNurse:            "Ns. Uji Prihatiningsih, S.Kep",
		ReportedAt:               "12/03/2025 12:14:22",
	}

	r.rooms["room-tulip-306"] = domain.PatientRoom{
		ID:                       "room-tulip-306",
		RoomNumber:               "Kamar Tulip 306",
		WardName:                 "Bangsal Tulip (Kelas VIP)",
		PatientInitials:          "Ny. R.A.",
		AgeGender:                "62 th / P",
		CurrentDiagnosis:         "Diabetes Melitus Tipe 2 dengan Ketoasidosis Diabetik (KAD)",
		ScenarioID:               "sc-02",
		RiskLevel:                domain.RiskLevelHigh,
		CriticalFlag:             "Glukosa Sewaktu 831.36 mg/dL (Krisis Ekstrim)",
		UrgentActionNeeded:       "Krisis Hiperglikemia: Evaluasi Turgor Kulit, Mulai Hidrasi IV Kristaloid",
		DoctorStatus:             "Visite Ruang Lain",
		IndependentActionAllowed: "Diizinkan Mandiri: Pasang IV Bore Besar, Guyur Cairan NaCl 0.9% 1000 mL dalam 1 Jam",
		TimeElapsedMinutes:       7,
		NoLab:                    "I-LAB-202504000360",
		AssignedNurse:            "Ns. Diah Kartika, AMK",
		ReportedAt:               "19/04/2025 07:15:30",
	}

	// 2. Scenarios
	r.scenarios["sc-01"] = domain.Scenario{
		ID:                      "sc-01",
		Code:                    "CARD-CRIT-01",
		Title:                   "Henti Jantung / Aritmia Letal Mengancam Nyawa",
		Category:                "Kardiologi",
		Department:              "Rawat Inap",
		RiskLevel:               domain.RiskLevelCritical,
		CriticalLabTrigger:      "Kalium Serum Kritis: < 2.5 mEq/L atau > 6.5 mEq/L",
		LabThresholdExample:     "Kalium 2.1 mEq/L dengan gambaran EKG aritmia ventrikel",
		Summary:                 "Pasien tidak responsif atau mengalami aritmia letal akut. Membutuhkan intervensi kompresi dada (RJP/CPR) instan tanpa menunggu kedatangan dokter bila nadi tidak teraba.",
		DoctorInCharge:          "dr. H. Prasetyo, Sp.JP, FIHA",
		ApprovalDate:            "12 Oktober 2026",
		DocumentRef:             "SOP-CDSS-CARD-04/RS-JIH-PWT",
		StandingOrderSummary:    "Aktivasi Code Blue segera, mulai kompresi dada 100-120x/menit, siapkan AED/defibrilator manual.",
		ImmediateActionRequired: true,
	}

	r.scenarios["sc-02"] = domain.Scenario{
		ID:                      "sc-02",
		Code:                    "MET-CRIT-02",
		Title:                   "Krisis Hiperglikemia Bergejala Akut (KAD / HHS)",
		Category:                "Metabolik & Lab",
		Department:              "Rawat Inap",
		RiskLevel:               domain.RiskLevelHigh,
		CriticalLabTrigger:      "GDS Kritis: > 450 mg/dL disertai asidosis",
		LabThresholdExample:     "Glukosa Darah Sewaktu 831.36 mg/dL, Ketonuria (+++)",
		Summary:                 "Pasien tampak dehidrasi berat dengan pernapasan cepat dan dalam. Perawat diizinkan memulai rehidrasi kristaloid awal sesuai protokol.",
		DoctorInCharge:          "dr. Anisa Rahmawati, Sp.PD, K-EMD",
		ApprovalDate:            "05 September 2026",
		DocumentRef:             "SOP-CDSS-ENDO-02/RS-JIH-PWT",
		StandingOrderSummary:    "Pasang akses IV bore besar, mulai hidrasi NaCl 0.9% 1000 mL dalam 1 jam pertama.",
		ImmediateActionRequired: true,
	}

	// 3. Guideline for sc-01
	r.guidelines["sc-01"] = domain.GuidelineDetail{
		ID:                  "guide-01",
		ScenarioID:          "sc-01",
		ScenarioTitle:       "Henti Jantung / Aritmia Letal Mengancam Nyawa",
		RiskLevel:           domain.RiskLevelCritical,
		CriticalLabValue:    "Kalium Serum Kritis: 2.1 mEq/L (Normal: 3.5 - 5.0 mEq/L)",
		DoctorInCharge:      "dr. H. Prasetyo, Sp.JP, FIHA",
		VerifiedByCommittee: "Komite Medik & Keperawatan Kritis RS JIH Purwokerto",
		LastUpdated:         "12 Oktober 2026",
		ImmediateIndependentActions: []domain.IndependentAction{
			{
				Step:        1,
				Action:      "Cek Respon Pasien & Nadi Karotis (< 10 Detik)",
				Rationale:   "Menentukan apakah pasien berada dalam status henti jantung. Jika nadi karotis tidak teraba, kompresi tidak boleh ditunda.",
				IsMandatory: true,
			},
			{
				Step:        2,
				Action:      "Mulai Kompresi Dada (CPR) Kualitas Tinggi Segera (100 - 120x/menit)",
				Rationale:   "Tindakan penyelamatan jiwa mandiri yang sah bagi perawat tersertifikasi BTCLS/ACLS tanpa menunggu dokter.",
				IsMandatory: true,
			},
			{
				Step:        3,
				Action:      "Instruksikan Rekan Perawat Mengaktifkan 'Code Blue' Bangsal",
				Rationale:   "Memanggil Tim Reaksi Cepat / Resusitasi Rumah Sakit ke Kamar 302.",
				IsMandatory: true,
			},
			{
				Step:        4,
				Action:      "Ambil & Pasang Alat Defibrilator / AED di Dada Pasien",
				Rationale:   "Analisis ritme irama jantung ventrikel fibrilasi (VF) atau pVT untuk kejutan listrik segera.",
				IsMandatory: true,
			},
		},
		EscalationProtocol: []domain.EscalationStage{
			{Stage: 1, TargetParty: "Tim Reaksi Cepat / Code Blue RS JIH", TimeThreshold: "< 1 Menit", ActionIfNoResponse: "Ulangi pengumuman speaker darurat"},
			{Stage: 2, TargetParty: "Dokter Jaga Bangsal / IGD Duty Officer", TimeThreshold: "< 3 Menit", ActionIfNoResponse: "Hubungi Supervisor Keperawatan RS"},
			{Stage: 3, TargetParty: "DPJP Kardiologi", TimeThreshold: "< 5 Menit", ActionIfNoResponse: "Tim Code Blue mengambil alih kepemimpinan klinis"},
		},
		Sbar: []domain.SbarStep{
			{Code: "S", Title: "Situation (Situasi)", Label: "Kondisi Akut Terkini", Content: "Lapor Dokter, saya perawat Bangsal Tulip. Pasien Kamar 302 mengalami henti sirkulasi akut mendadak, kompresi dada sedang berlangsung dan Code Blue telah diaktifkan.", Instructions: "Sebutkan identitas pasien, nomor kamar, dan masalah utama dalam kalimat pertama."},
			{Code: "B", Title: "Background (Latar Belakang)", Label: "Riwayat & Nilai Kritis", Content: "Pasien rawat post-op laparatomi. Hasil laboratorium Kalium kritis terkonfirmasi 2.1 mEq/L.", Instructions: "Sampaikan diagnosa awal dan critical lab flag."},
			{Code: "A", Title: "Assessment (Penilaian)", Label: "Analisis Perawat", Content: "Penilaian kami: Pasien mengalami aritmia ventrikel letal terpicu hipokalemia berat. Siklus CPR kedua sedang berjalan.", Instructions: "Sampaikan interpretasi klinis perawat."},
			{Code: "R", Title: "Recommendation (Rekomendasi)", Label: "Permintaan Instruksi", Content: "Kami membutuhkan kehadiran dokter resusitator segera di lokasi, arahan ritme kejut listrik, dan protokol koreksi kalium darurat.", Instructions: "Minta tindakan yang jelas dan catat instruksi dokter dengan metode TBaK."},
		},
		MonitoringInterval: "Evaluasi ritme & nadi tiap 2 menit siklus CPR.",
		CriticalSignsToWatch: []string{
			"Kembalinya pulsasi nadi karotis spontan (ROSC)",
			"Gambaran ritme EKG pasca kejutan defibrilator",
			"Refleks pupil dan pergerakan ekstremitas",
		},
	}
}

func (r *inMemoryRepository) GetPatientRooms() ([]domain.PatientRoom, error) {
	r.mu.RLock()
	defer r.mu.RUnlock()
	list := make([]domain.PatientRoom, 0, len(r.rooms))
	for _, room := range r.rooms {
		list = append(list, room)
	}
	return list, nil
}

func (r *inMemoryRepository) GetPatientRoomByID(id string) (*domain.PatientRoom, error) {
	r.mu.RLock()
	defer r.mu.RUnlock()
	room, exists := r.rooms[id]
	if !exists {
		return nil, errors.New("room not found")
	}
	return &room, nil
}

func (r *inMemoryRepository) SavePatientRoom(room domain.PatientRoom) error {
	r.mu.Lock()
	defer r.mu.Unlock()
	r.rooms[room.ID] = room
	return nil
}

func (r *inMemoryRepository) DeletePatientRoom(id string) error {
	r.mu.Lock()
	defer r.mu.Unlock()
	delete(r.rooms, id)
	return nil
}

func (r *inMemoryRepository) GetScenarios() ([]domain.Scenario, error) {
	r.mu.RLock()
	defer r.mu.RUnlock()
	list := make([]domain.Scenario, 0, len(r.scenarios))
	for _, sc := range r.scenarios {
		list = append(list, sc)
	}
	return list, nil
}

func (r *inMemoryRepository) GetScenarioByID(id string) (*domain.Scenario, error) {
	r.mu.RLock()
	defer r.mu.RUnlock()
	sc, exists := r.scenarios[id]
	if !exists {
		return nil, errors.New("scenario not found")
	}
	return &sc, nil
}

func (r *inMemoryRepository) GetGuidelineByScenarioID(scenarioID string) (*domain.GuidelineDetail, error) {
	r.mu.RLock()
	defer r.mu.RUnlock()
	g, exists := r.guidelines[scenarioID]
	if !exists {
		// Fallback to sc-01 if not found
		if defaultG, ok := r.guidelines["sc-01"]; ok {
			return &defaultG, nil
		}
		return nil, errors.New("guideline not found")
	}
	return &g, nil
}

func (r *inMemoryRepository) GetLabReports() ([]domain.LabReport, error) {
	r.mu.RLock()
	defer r.mu.RUnlock()
	return r.labReports, nil
}

func (r *inMemoryRepository) SaveLabReport(report domain.LabReport) error {
	r.mu.Lock()
	defer r.mu.Unlock()
	r.labReports = append([]domain.LabReport{report}, r.labReports...)
	return nil
}

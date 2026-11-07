package domain

type LabReport struct {
	ID                       string    `json:"id"`
	RM                       string    `json:"rm"`
	EPS                      string    `json:"eps"`
	PatientName              string    `json:"patientName"`
	RoomNumber               string    `json:"roomNumber"`
	WardName                 string    `json:"wardName"`
	NoLab                    string    `json:"noLab"`
	Layanan                  string    `json:"layanan"`
	FlagKritis               string    `json:"flagKritis"`
	Pemeriksaan              string    `json:"pemeriksaan"`
	Hasil                    string    `json:"hasil"`
	Satuan                   string    `json:"satuan"`
	ReferenceRange           string    `json:"referenceRange"`
	JamTemu                  string    `json:"jamTemu"`
	JamDilapor               string    `json:"jamDilapor"`
	DilaporOleh              string    `json:"dilaporOleh"`
	TerimaOleh               string    `json:"terimaOleh"`
	NamaPerawat              string    `json:"namaPerawat"`
	Dokter                   string    `json:"dokter"`
	RiskLevel                RiskLevel `json:"riskLevel"`
	ClinicalNote             string    `json:"clinicalNote"`
	UrgentActionNeeded       string    `json:"urgentActionNeeded"`
	IndependentActionAllowed string    `json:"independentActionAllowed"`
	Status                   string    `json:"status"` // Terkirim ke Bangsal / Diterima Perawat
}

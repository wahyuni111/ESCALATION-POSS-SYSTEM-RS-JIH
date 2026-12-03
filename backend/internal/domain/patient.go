package domain

type RiskLevel int

const (
	RiskLevelLow      RiskLevel = 1 // Stabil / Observasi Rutin
	RiskLevelModerate RiskLevel = 2 // Perhatian Khusus
	RiskLevelHigh     RiskLevel = 3 // Siaga Eskalasi
	RiskLevelCritical RiskLevel = 4 // Kritis / Tindakan Instan
)

type PatientRoom struct {
	ID                       string    `json:"id"`
	RoomNumber               string    `json:"roomNumber"`
	WardName                 string    `json:"wardName"`
	PatientInitials          string    `json:"patientInitials"`
	AgeGender                string    `json:"ageGender"`
	RMNumber                 string    `json:"rmNumber,omitempty"`
	EpisodeNumber            string    `json:"episodeNumber,omitempty"`
	NoLab                    string    `json:"noLab,omitempty"`
	LayananPanel             string    `json:"layananPanel,omitempty"`
	CurrentDiagnosis         string    `json:"currentDiagnosis"`
	ScenarioID               string    `json:"scenarioId"`
	RiskLevel                RiskLevel `json:"riskLevel"`
	CriticalFlag             string    `json:"criticalFlag"`
	UrgentActionNeeded       string    `json:"urgentActionNeeded"`
	DoctorInCharge           string    `json:"doctorInCharge,omitempty"`
	DoctorStatus             string    `json:"doctorStatus"`
	IndependentActionAllowed string    `json:"independentActionAllowed"`
	TimeElapsedMinutes       int       `json:"timeElapsedMinutes"`
	ReportedAt               string    `json:"reportedAt,omitempty"`
	NurseReceiver            string    `json:"nurseReceiver,omitempty"`
	AssignedNurse            string    `json:"assignedNurse,omitempty"`
	MLModelUsed              string    `json:"mlModelUsed,omitempty"`
	MLConfidence             float64   `json:"mlConfidence,omitempty"`
	InferenceSource          string    `json:"inferenceSource,omitempty"`
}

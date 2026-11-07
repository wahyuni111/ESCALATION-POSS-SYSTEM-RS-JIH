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
	CurrentDiagnosis         string    `json:"currentDiagnosis"`
	ScenarioID               string    `json:"scenarioId"`
	RiskLevel                RiskLevel `json:"riskLevel"`
	CriticalFlag             string    `json:"criticalFlag"`
	UrgentActionNeeded       string    `json:"urgentActionNeeded"`
	DoctorStatus             string    `json:"doctorStatus"`
	IndependentActionAllowed string    `json:"independentActionAllowed"`
	TimeElapsedMinutes       int       `json:"timeElapsedMinutes"`
	NoLab                    string    `json:"noLab,omitempty"`
	AssignedNurse            string    `json:"assignedNurse,omitempty"`
	ReportedAt               string    `json:"reportedAt,omitempty"`
}

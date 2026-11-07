package domain

type SbarStep struct {
	Code         string `json:"code"`  // S, B, A, R
	Title        string `json:"title"` // Situation, Background, Assessment, Recommendation
	Label        string `json:"label"`
	Content      string `json:"content"`
	Instructions string `json:"instructions"`
}

type IndependentAction struct {
	Step        int    `json:"step"`
	Action      string `json:"action"`
	Rationale   string `json:"rationale"`
	IsMandatory bool   `json:"isMandatory"`
}

type EscalationStage struct {
	Stage              int    `json:"stage"`
	TargetParty        string `json:"targetParty"`
	TimeThreshold      string `json:"timeThreshold"`
	ActionIfNoResponse string `json:"actionIfNoResponse"`
}

type GuidelineDetail struct {
	ID                          string              `json:"id"`
	ScenarioID                  string              `json:"scenarioId"`
	ScenarioTitle               string              `json:"scenarioTitle"`
	RiskLevel                   RiskLevel           `json:"riskLevel"`
	CriticalLabValue            string              `json:"criticalLabValue"`
	DoctorInCharge              string              `json:"doctorInCharge"`
	VerifiedByCommittee         string              `json:"verifiedByCommittee"`
	LastUpdated                 string              `json:"lastUpdated"`
	ImmediateIndependentActions []IndependentAction `json:"immediateIndependentActions"`
	EscalationProtocol          []EscalationStage   `json:"escalationProtocol"`
	Sbar                        []SbarStep          `json:"sbar"`
	MonitoringInterval          string              `json:"monitoringInterval"`
	CriticalSignsToWatch        []string            `json:"criticalSignsToWatch"`
}

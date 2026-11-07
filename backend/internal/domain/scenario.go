package domain

type Scenario struct {
	ID                      string    `json:"id"`
	Code                    string    `json:"code"`
	Title                   string    `json:"title"`
	Category                string    `json:"category"`
	Department              string    `json:"department"`
	RiskLevel               RiskLevel `json:"riskLevel"`
	CriticalLabTrigger      string    `json:"criticalLabTrigger"`
	LabThresholdExample     string    `json:"labThresholdExample"`
	Summary                 string    `json:"summary"`
	DoctorInCharge          string    `json:"doctorInCharge"`
	ApprovalDate            string    `json:"approvalDate"`
	DocumentRef             string    `json:"documentRef"`
	StandingOrderSummary    string    `json:"standingOrderSummary"`
	ImmediateActionRequired bool      `json:"immediateActionRequired"`
}

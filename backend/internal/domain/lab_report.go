package domain

type LabReport struct {
	ID                       string             `json:"id"`
	No                       int                `json:"no,omitempty"`
	RM                       string             `json:"rm"`
	EPS                      string             `json:"eps"`
	PatientRoomID            string             `json:"patientRoomId,omitempty"`
	PatientName              string             `json:"patientName"`
	RoomNumber               string             `json:"roomNumber"`
	WardName                 string             `json:"wardName"`
	NoLab                    string             `json:"noLab"`
	Layanan                  string             `json:"layanan"`
	FlagKritis               string             `json:"flagKritis"`
	Pemeriksaan              string             `json:"pemeriksaan"`
	Hasil                    string             `json:"hasil"`
	Satuan                   string             `json:"satuan"`
	ReferenceRange           string             `json:"referenceRange"`
	JamTemu                  string             `json:"jamTemu"`
	JamDilapor               string             `json:"jamDilapor"`
	DilaporOleh              string             `json:"dilaporOleh"`
	TerimaOleh               string             `json:"terimaOleh"`
	NamaPerawat              string             `json:"namaPerawat"`
	Dokter                   string             `json:"dokter"`
	RiskLevel                RiskLevel          `json:"riskLevel"`
	IsCritical               bool               `json:"isCritical,omitempty"`
	ClinicalNote             string             `json:"clinicalNote"`
	UrgentActionNeeded       string             `json:"urgentActionNeeded"`
	IndependentActionAllowed string             `json:"independentActionAllowed"`
	Status                   string             `json:"status"` // Terkirim ke Bangsal / Diterima Perawat
	Age                      int                `json:"age,omitempty"`
	Gender                   string             `json:"gender,omitempty"`
	Shift                    string             `json:"shift,omitempty"`
	AutoClassify             bool               `json:"autoClassify,omitempty"`
	MLModelUsed              string             `json:"mlModelUsed,omitempty"`
	MLConfidence             float64            `json:"mlConfidence,omitempty"`
	InferenceSource          string             `json:"inferenceSource,omitempty"`
	LabValues                map[string]float64 `json:"labValues,omitempty"`
}

// MLPredictionResult merepresentasikan hasil klasifikasi dari layanan Python ML API.
type MLPredictionResult struct {
	Success                      bool               `json:"success"`
	ModelName                    string             `json:"model_name"`
	PredictedRiskLevel           RiskLevel          `json:"predicted_risk_level"`
	Confidence                   float64            `json:"confidence"`
	Probabilities                map[string]float64 `json:"probabilities"`
	DetectedParam                string             `json:"detected_param"`
	RecommendedScenarioID        string             `json:"recommended_scenario_id"`
	SlaTarget                    string             `json:"sla_target"`
	RecommendedUrgentAction      string             `json:"recommended_urgent_action"`
	RecommendedIndependentAction string             `json:"recommended_independent_action"`
	InferenceSource              string             `json:"inference_source"`
}

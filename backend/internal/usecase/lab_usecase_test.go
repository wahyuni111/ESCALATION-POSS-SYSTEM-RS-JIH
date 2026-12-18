package usecase

import (
	"errors"
	"testing"

	"jih-careguide/backend/internal/domain"
	"jih-careguide/backend/internal/repository"
)

type mockPredictor struct {
	ready bool
	res   *domain.MLPredictionResult
	err   error
}

func (m *mockPredictor) Health() bool {
	return m.ready
}

func (m *mockPredictor) MetricsReport() (map[string]any, error) {
	return map[string]any{
		"selected_production_model": "HistGradientBoosting (Tuned)",
	}, nil
}

func (m *mockPredictor) Predict(report domain.LabReport) (*domain.MLPredictionResult, error) {
	if m.err != nil {
		return nil, m.err
	}
	return m.res, nil
}

func TestDispatchCriticalLabUsesMLPrediction(t *testing.T) {
	repo := repository.NewInMemoryRepository()
	predictor := &mockPredictor{
		ready: true,
		res: &domain.MLPredictionResult{
			Success:                      true,
			ModelName:                    "HistGradientBoosting (Tuned)",
			PredictedRiskLevel:           domain.RiskLevelCritical,
			Confidence:                   0.9988,
			RecommendedScenarioID:        "sc-03",
			RecommendedUrgentAction:      "Berikan O2 NRM 15 Lpm",
			RecommendedIndependentAction: "Diizinkan Mandiri: Posisi Semi-Fowler",
			InferenceSource:              "ml-python-api",
		},
	}

	lu := NewLabUsecase(repo, predictor)
	room, err := lu.DispatchCriticalLab(domain.LabReport{
		RoomNumber:   "Kamar Tulip 302",
		WardName:     "Bangsal Tulip (Kelas VIP)",
		PatientName:  "Tn. S.W.",
		Pemeriksaan:  "PO2",
		Hasil:        "42",
		Satuan:       "mm Hg",
		AutoClassify: true,
	})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if room.RiskLevel != domain.RiskLevelCritical {
		t.Fatalf("expected risk level 4, got %d", room.RiskLevel)
	}
	if room.ScenarioID != "sc-03" {
		t.Fatalf("expected scenario sc-03, got %s", room.ScenarioID)
	}
	if room.InferenceSource != "ml-python-api" {
		t.Fatalf("expected ml-python-api source, got %s", room.InferenceSource)
	}
}

func TestDispatchCriticalLabIgnoresManualRiskAndFlag(t *testing.T) {
	repo := repository.NewInMemoryRepository()
	predictor := &mockPredictor{
		ready: true,
		res: &domain.MLPredictionResult{
			Success:                      true,
			ModelName:                    "HistGradientBoosting (Tuned)",
			PredictedRiskLevel:           domain.RiskLevelModerate,
			Confidence:                   0.91,
			RecommendedScenarioID:        "sc-05",
			RecommendedUrgentAction:      "Observasi berkala",
			RecommendedIndependentAction: "Monitor tanda vital",
			InferenceSource:              "ml-python-api",
		},
	}

	lu := NewLabUsecase(repo, predictor)
	room, err := lu.DispatchCriticalLab(domain.LabReport{
		RoomNumber:   "Kamar Tulip 302",
		WardName:     "Bangsal Tulip (Kelas VIP)",
		PatientName:  "Tn. S.W.",
		Pemeriksaan:  "Kalium",
		Hasil:        "5.6",
		Satuan:       "mmol/L",
		RiskLevel:    domain.RiskLevelCritical,
		FlagKritis:   "**",
		AutoClassify: false,
	})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if room.RiskLevel != domain.RiskLevelModerate {
		t.Fatalf("expected ML risk level 2 to override manual level 4, got %d", room.RiskLevel)
	}
	reports, err := lu.GetLabReports()
	if err != nil || len(reports) == 0 {
		t.Fatalf("expected saved lab report, got err=%v len=%d", err, len(reports))
	}
	if reports[0].FlagKritis != "*" {
		t.Fatalf("expected derived flag '*' for level 2, got %q", reports[0].FlagKritis)
	}
}

func TestPredictLabRiskFallsBackWhenMLOffline(t *testing.T) {
	repo := repository.NewInMemoryRepository()
	predictor := &mockPredictor{
		ready: false,
		err:   errors.New("connection refused"),
	}

	lu := NewLabUsecase(repo, predictor)
	res, err := lu.PredictLabRisk(domain.LabReport{
		Pemeriksaan: "Trombosit",
		Hasil:       "16",
		Satuan:      "10^3/uL",
	})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if res.InferenceSource != "golang-fallback-rule" {
		t.Fatalf("expected fallback source, got %s", res.InferenceSource)
	}
	if res.PredictedRiskLevel != domain.RiskLevelHigh {
		t.Fatalf("expected risk level 3 for platelet 16 K/uL, got %d", res.PredictedRiskLevel)
	}
}

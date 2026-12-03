package http

import (
	"bytes"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"testing"

	"jih-careguide/backend/internal/domain"
	"jih-careguide/backend/internal/repository"
	"jih-careguide/backend/internal/usecase"
)

type stubMLPredictor struct{}

func (s *stubMLPredictor) Health() bool { return true }

func (s *stubMLPredictor) MetricsReport() (map[string]any, error) {
	return map[string]any{
		"selected_production_model": "HistGradientBoosting (Tuned)",
	}, nil
}

func (s *stubMLPredictor) Predict(report domain.LabReport) (*domain.MLPredictionResult, error) {
	return &domain.MLPredictionResult{
		Success:                      true,
		ModelName:                    "HistGradientBoosting (Tuned)",
		PredictedRiskLevel:           domain.RiskLevelCritical,
		Confidence:                   0.9988,
		Probabilities:                map[string]float64{"4": 0.9988},
		DetectedParam:                "po2",
		RecommendedScenarioID:        "sc-03",
		SlaTarget:                    "Segera (< 5 Menit)",
		RecommendedUrgentAction:      "Berikan O2 NRM 15 Lpm",
		RecommendedIndependentAction: "Diizinkan Mandiri: Semi-Fowler",
		InferenceSource:              "ml-python-api",
	}, nil
}

func TestRouterHealthAndPredictEndpoints(t *testing.T) {
	repo := repository.NewInMemoryRepository()
	cu := usecase.NewClinicalUsecase(repo)
	lu := usecase.NewLabUsecase(repo, &stubMLPredictor{})
	router := NewRouter(NewClinicalHandler(cu, lu))

	// 1. Test GET /api/v1/health
	reqHealth := httptest.NewRequest(http.MethodGet, "/api/v1/health", nil)
	recHealth := httptest.NewRecorder()
	router.ServeHTTP(recHealth, reqHealth)
	if recHealth.Code != http.StatusOK {
		t.Fatalf("expected 200 on health, got %d", recHealth.Code)
	}

	// 2. Test POST /api/v1/predict
	payload := `{"pemeriksaan":"PO2","hasil":"42","satuan":"mm Hg"}`
	reqPred := httptest.NewRequest(http.MethodPost, "/api/v1/predict", bytes.NewBufferString(payload))
	recPred := httptest.NewRecorder()
	router.ServeHTTP(recPred, reqPred)
	if recPred.Code != http.StatusOK {
		t.Fatalf("expected 200 on predict, got %d", recPred.Code)
	}

	var parsed struct {
		Success bool                       `json:"success"`
		Data    domain.MLPredictionResult  `json:"data"`
	}
	if err := json.Unmarshal(recPred.Body.Bytes(), &parsed); err != nil {
		t.Fatalf("failed to parse predict json: %v", err)
	}
	if !parsed.Success || parsed.Data.PredictedRiskLevel != domain.RiskLevelCritical {
		t.Fatalf("unexpected predict response: %+v", parsed)
	}
}

func TestMimicSeedRoomsClearAndReset(t *testing.T) {
	repo := repository.NewInMemoryRepository()
	cu := usecase.NewClinicalUsecase(repo)
	lu := usecase.NewLabUsecase(repo, &stubMLPredictor{})
	router := NewRouter(NewClinicalHandler(cu, lu))

	// 1. Cek GET /api/v1/rooms memuat 8 kasus MIMIC-IV + prediksi ML
	reqRooms := httptest.NewRequest(http.MethodGet, "/api/v1/rooms", nil)
	recRooms := httptest.NewRecorder()
	router.ServeHTTP(recRooms, reqRooms)
	if recRooms.Code != http.StatusOK {
		t.Fatalf("expected 200 on rooms, got %d", recRooms.Code)
	}

	var roomsResp struct {
		Success bool                 `json:"success"`
		Data    []domain.PatientRoom `json:"data"`
	}
	if err := json.Unmarshal(recRooms.Body.Bytes(), &roomsResp); err != nil {
		t.Fatalf("failed to parse rooms json: %v", err)
	}
	if len(roomsResp.Data) != 8 {
		t.Fatalf("expected 8 MIMIC-IV rooms, got %d", len(roomsResp.Data))
	}
	if roomsResp.Data[0].MLModelUsed != "HistGradientBoosting (Tuned)" {
		t.Fatalf("expected ML model metadata on room, got %q", roomsResp.Data[0].MLModelUsed)
	}

	// 2. Cek POST /api/v1/rooms/clear-normal menghapus kamar Level 1
	reqClear := httptest.NewRequest(http.MethodPost, "/api/v1/rooms/clear-normal", nil)
	recClear := httptest.NewRecorder()
	router.ServeHTTP(recClear, reqClear)
	if recClear.Code != http.StatusOK {
		t.Fatalf("expected 200 on clear-normal, got %d", recClear.Code)
	}

	afterClear, err := cu.GetAllRooms()
	if err != nil {
		t.Fatalf("failed to get rooms after clear: %v", err)
	}
	if len(afterClear) != 7 {
		t.Fatalf("expected 7 rooms after clearing 1 normal room, got %d", len(afterClear))
	}

	// 3. Cek POST /api/v1/reset memulihkan kembali 8 kasus MIMIC-IV
	reqReset := httptest.NewRequest(http.MethodPost, "/api/v1/reset", nil)
	recReset := httptest.NewRecorder()
	router.ServeHTTP(recReset, reqReset)
	if recReset.Code != http.StatusOK {
		t.Fatalf("expected 200 on reset, got %d", recReset.Code)
	}

	afterReset, err := cu.GetAllRooms()
	if err != nil {
		t.Fatalf("failed to get rooms after reset: %v", err)
	}
	if len(afterReset) != 8 {
		t.Fatalf("expected 8 rooms after reset, got %d", len(afterReset))
	}
}

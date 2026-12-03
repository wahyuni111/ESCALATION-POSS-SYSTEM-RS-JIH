package mlclient

import (
	"bytes"
	"encoding/json"
	"errors"
	"net/http"
	"os"
	"strings"
	"time"

	"jih-careguide/backend/internal/domain"
)

// RiskPredictor mengabstraksikan pemanggilan layanan inferensi model ML.
type RiskPredictor interface {
	Predict(report domain.LabReport) (*domain.MLPredictionResult, error)
	Health() bool
	MetricsReport() (map[string]any, error)
}

type HTTPMLPredictor struct {
	baseURL    string
	httpClient *http.Client
}

// NewHTTPMLPredictor membuat klien HTTP untuk layanan prediksi Python di port 8000.
func NewHTTPMLPredictor(baseURL string) *HTTPMLPredictor {
	cleanURL := strings.TrimRight(strings.TrimSpace(baseURL), "/")
	if cleanURL == "" {
		cleanURL = "http://127.0.0.1:8000"
	}
	return &HTTPMLPredictor{
		baseURL: cleanURL,
		httpClient: &http.Client{
			Timeout: 10 * time.Second,
		},
	}
}

func (c *HTTPMLPredictor) Health() bool {
	resp, err := c.httpClient.Get(c.baseURL + "/health")
	if err != nil {
		return false
	}
	defer resp.Body.Close()
	return resp.StatusCode == http.StatusOK
}

func (c *HTTPMLPredictor) MetricsReport() (map[string]any, error) {
	if resp, err := c.httpClient.Get(c.baseURL + "/health"); err == nil {
		defer resp.Body.Close()
		if resp.StatusCode == http.StatusOK {
			var healthPayload map[string]any
			if decErr := json.NewDecoder(resp.Body).Decode(&healthPayload); decErr == nil {
				if cvReport, ok := healthPayload["cv_report"].(map[string]any); ok && len(cvReport) > 0 {
					cvReport["source"] = "ml-python-api"
					return cvReport, nil
				}
			}
		}
	}

	candidates := []string{
		"ml/artifacts/cv_tuning_report.json",
		"../ml/artifacts/cv_tuning_report.json",
		"../../ml/artifacts/cv_tuning_report.json",
		"../../../ml/artifacts/cv_tuning_report.json",
		"../../../../ml/artifacts/cv_tuning_report.json",
	}
	for _, path := range candidates {
		raw, err := os.ReadFile(path)
		if err == nil {
			var report map[string]any
			if unmarshalErr := json.Unmarshal(raw, &report); unmarshalErr == nil {
				report["source"] = "artifact-json"
				return report, nil
			}
		}
	}

	return nil, errors.New("laporan metrik evaluasi ML tidak ditemukan")
}

func (c *HTTPMLPredictor) Predict(report domain.LabReport) (*domain.MLPredictionResult, error) {
	payload := map[string]any{
		"pemeriksaan": report.Pemeriksaan,
		"hasil":       report.Hasil,
		"satuan":      report.Satuan,
		"anchor_age":  report.Age,
		"gender":      report.Gender,
		"shift":       report.Shift,
		"lab_values":  report.LabValues,
	}

	bodyBytes, err := json.Marshal(payload)
	if err != nil {
		return nil, err
	}

	req, err := http.NewRequest(http.MethodPost, c.baseURL+"/predict", bytes.NewReader(bodyBytes))
	if err != nil {
		return nil, err
	}
	req.Header.Set("Content-Type", "application/json")

	resp, err := c.httpClient.Do(req)
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()

	if resp.StatusCode != http.StatusOK {
		return nil, errors.New("ml prediction service returned non-200 status")
	}

	var result domain.MLPredictionResult
	if err := json.NewDecoder(resp.Body).Decode(&result); err != nil {
		return nil, err
	}
	result.InferenceSource = "ml-python-api"
	return &result, nil
}

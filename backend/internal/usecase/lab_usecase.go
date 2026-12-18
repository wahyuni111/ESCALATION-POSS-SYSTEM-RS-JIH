package usecase

import (
	"errors"
	"strconv"
	"strings"
	"time"

	"jih-careguide/backend/internal/domain"
	"jih-careguide/backend/internal/mlclient"
	"jih-careguide/backend/internal/repository"
)

type LabUsecase interface {
	PredictLabRisk(report domain.LabReport) (*domain.MLPredictionResult, error)
	DispatchCriticalLab(report domain.LabReport) (*domain.PatientRoom, error)
	GetLabReports() ([]domain.LabReport, error)
	DeleteLabReport(id string, resetRoom bool) error
	GetMLMetricsReport() (map[string]any, error)
	IsMLReady() bool
}

type labUsecase struct {
	repo      repository.ClinicalRepository
	predictor mlclient.RiskPredictor
}

func NewLabUsecase(repo repository.ClinicalRepository, predictor mlclient.RiskPredictor) LabUsecase {
	return &labUsecase{
		repo:      repo,
		predictor: predictor,
	}
}

func (u *labUsecase) IsMLReady() bool {
	if u.predictor == nil {
		return false
	}
	return u.predictor.Health()
}

func (u *labUsecase) GetMLMetricsReport() (map[string]any, error) {
	if u.predictor == nil {
		return nil, errors.New("ml predictor not configured")
	}
	return u.predictor.MetricsReport()
}

func (u *labUsecase) PredictLabRisk(report domain.LabReport) (*domain.MLPredictionResult, error) {
	if strings.TrimSpace(report.Pemeriksaan) == "" && len(report.LabValues) == 0 {
		return nil, errors.New("lab test or lab values are required for prediction")
	}

	if u.predictor != nil {
		if prediction, err := u.predictor.Predict(report); err == nil && prediction != nil {
			return prediction, nil
		}
	}

	return fallbackRulePrediction(report), nil
}

func (u *labUsecase) DispatchCriticalLab(report domain.LabReport) (*domain.PatientRoom, error) {
	if report.RoomNumber == "" {
		return nil, errors.New("room number is required")
	}
	if report.Pemeriksaan == "" || report.Hasil == "" {
		return nil, errors.New("lab test and result are required")
	}

	if report.ID == "" {
		report.ID = "lab-" + time.Now().Format("20060102150405")
	}
	if report.Status == "" {
		report.Status = "Terkirim ke Bangsal"
	}

	prediction, err := u.PredictLabRisk(report)
	scenarioID := "sc-01"
	if err == nil && prediction != nil {
		scenarioID = prediction.RecommendedScenarioID
		report.MLModelUsed = prediction.ModelName
		report.MLConfidence = prediction.Confidence
		report.InferenceSource = prediction.InferenceSource
		// Selalu gunakan hasil klasifikasi ML/fallback server, bukan input manual laboran
		report.RiskLevel = prediction.PredictedRiskLevel
		if strings.TrimSpace(report.UrgentActionNeeded) == "" {
			report.UrgentActionNeeded = prediction.RecommendedUrgentAction
		}
		if strings.TrimSpace(report.IndependentActionAllowed) == "" {
			report.IndependentActionAllowed = prediction.RecommendedIndependentAction
		}
	} else {
		scenarioID = mapScenarioByTest(report.Pemeriksaan, report.RiskLevel)
	}

	roomID := strings.TrimSpace(report.PatientRoomID)
	if roomID == "" {
		roomID = "room-" + strings.ToLower(strings.ReplaceAll(report.RoomNumber, " ", "-"))
	}
	report.PatientRoomID = roomID
	report.IsCritical = report.RiskLevel >= domain.RiskLevelHigh
	// Flag kritis LIS selalu diturunkan otomatis dari level risiko hasil prediksi ML
	if report.RiskLevel >= domain.RiskLevelHigh {
		report.FlagKritis = "**"
	} else if report.RiskLevel == domain.RiskLevelModerate {
		report.FlagKritis = "*"
	} else {
		report.FlagKritis = "Normal"
	}

	// 1. Save lab audit report
	_ = u.repo.SaveLabReport(report)

	// 2. Sync to active patient room for nurse station (pertahankan metadata MIMIC-IV bila tersedia)
	updatedRoom := domain.PatientRoom{
		ID:                       roomID,
		RoomNumber:               report.RoomNumber,
		WardName:                 report.WardName,
		PatientInitials:          report.PatientName,
		AgeGender:                "Dewasa",
		RMNumber:                 report.RM,
		EpisodeNumber:            report.EPS,
		NoLab:                    report.NoLab,
		LayananPanel:             report.Layanan,
		CurrentDiagnosis:         report.ClinicalNote,
		ScenarioID:               scenarioID,
		RiskLevel:                report.RiskLevel,
		CriticalFlag:             report.Pemeriksaan + " " + report.Hasil + " " + report.Satuan + " (" + report.FlagKritis + ") • " + report.Layanan,
		UrgentActionNeeded:       report.UrgentActionNeeded,
		DoctorInCharge:           report.Dokter,
		DoctorStatus:             "Menunggu Konfirmasi DPJP",
		IndependentActionAllowed: report.IndependentActionAllowed,
		TimeElapsedMinutes:       1,
		ReportedAt:               report.JamDilapor,
		NurseReceiver:            report.NamaPerawat,
		AssignedNurse:            report.NamaPerawat,
		MLModelUsed:              report.MLModelUsed,
		MLConfidence:             report.MLConfidence,
		InferenceSource:          report.InferenceSource,
	}

	if existing, lookupErr := u.repo.GetPatientRoomByID(roomID); lookupErr == nil && existing != nil {
		updatedRoom.RoomNumber = existing.RoomNumber
		updatedRoom.WardName = existing.WardName
		updatedRoom.PatientInitials = existing.PatientInitials
		updatedRoom.AgeGender = existing.AgeGender
		if updatedRoom.RMNumber == "" {
			updatedRoom.RMNumber = existing.RMNumber
		}
		if updatedRoom.EpisodeNumber == "" {
			updatedRoom.EpisodeNumber = existing.EpisodeNumber
		}
		updatedRoom.CurrentDiagnosis = existing.CurrentDiagnosis
		updatedRoom.DoctorStatus = existing.DoctorStatus
		if updatedRoom.DoctorInCharge == "" {
			updatedRoom.DoctorInCharge = existing.DoctorInCharge
		}
		if existing.AssignedNurse != "" {
			updatedRoom.AssignedNurse = existing.AssignedNurse
		}
	} else if strings.TrimSpace(updatedRoom.CurrentDiagnosis) == "" {
		updatedRoom.CurrentDiagnosis = report.Layanan
	}

	if err := u.repo.SavePatientRoom(updatedRoom); err != nil {
		return nil, err
	}

	return &updatedRoom, nil
}

func (u *labUsecase) GetLabReports() ([]domain.LabReport, error) {
	return u.repo.GetLabReports()
}

func (u *labUsecase) DeleteLabReport(id string, resetRoom bool) error {
	if strings.TrimSpace(id) == "" {
		return errors.New("lab report id is required")
	}
	return u.repo.DeleteLabReport(id, resetRoom)
}

// fallbackRulePrediction menjaga ketahanan backend saat server Python ML sedang tidak aktif.
func fallbackRulePrediction(report domain.LabReport) *domain.MLPredictionResult {
	val := parseFirstFloat(report.Hasil)
	level := evaluateFallbackLevel(report.Pemeriksaan, report.Satuan, val, report.RiskLevel)
	scenarioID := mapScenarioByTest(report.Pemeriksaan, level)

	slaMap := map[domain.RiskLevel]string{
		domain.RiskLevelCritical: "Segera (< 5 Menit)",
		domain.RiskLevelHigh:     "Siaga (< 15 Menit)",
		domain.RiskLevelModerate: "Evaluasi (< 60 Menit)",
		domain.RiskLevelLow:      "Rutin Per Shift (8 Jam)",
	}

	return &domain.MLPredictionResult{
		Success:                      true,
		ModelName:                    "RS JIH Clinical Fallback Rules (ML Offline)",
		PredictedRiskLevel:           level,
		Confidence:                   1.0,
		Probabilities:                map[string]float64{strconv.Itoa(int(level)): 1.0},
		DetectedParam:                strings.ToLower(report.Pemeriksaan),
		RecommendedScenarioID:        scenarioID,
		SlaTarget:                    slaMap[level],
		RecommendedUrgentAction:      "Evaluasi klinis sesuai protokol bangsal & komunikasi SBAR ke DPJP.",
		RecommendedIndependentAction: "Diizinkan Mandiri: Monitor tanda vital dan jalankan prosedur stabilisasi awal RS JIH.",
		InferenceSource:              "golang-fallback-rule",
	}
}

func parseFirstFloat(raw string) float64 {
	cleaned := strings.NewReplacer(">", "", "<", "", ",", ".").Replace(strings.TrimSpace(raw))
	fields := strings.Fields(cleaned)
	if len(fields) == 0 {
		return 0
	}
	v, _ := strconv.ParseFloat(fields[0], 64)
	return v
}

func evaluateFallbackLevel(pemeriksaan, satuan string, val float64, existing domain.RiskLevel) domain.RiskLevel {
	lower := strings.ToLower(pemeriksaan)
	switch {
	case strings.Contains(lower, "po2") && val > 0 && val < 55:
		return domain.RiskLevelCritical
	case strings.Contains(lower, "pco2") && (val > 60 || (val > 0 && val < 20)):
		return domain.RiskLevelCritical
	case strings.Contains(lower, "ph") && (val < 7.20 || val > 7.60):
		return domain.RiskLevelCritical
	case (strings.Contains(lower, "kalium") || strings.Contains(lower, "potassium")) && (val < 2.5 || val > 6.5):
		return domain.RiskLevelCritical
	case (strings.Contains(lower, "natrium") || strings.Contains(lower, "sodium")) && (val < 120 || val > 160):
		return domain.RiskLevelCritical
	case strings.Contains(lower, "troponin") && val > 0.10:
		return domain.RiskLevelCritical
	case (strings.Contains(lower, "glukosa") || strings.Contains(lower, "gds")) && (val > 450 || (val > 0 && val < 50)):
		return domain.RiskLevelHigh
	case strings.Contains(lower, "laktat") && val > 3.0:
		return domain.RiskLevelHigh
	case strings.Contains(lower, "trombosit"):
		scaled := val
		if strings.Contains(strings.ToLower(satuan), "10^3") || val < 1000 {
			scaled = val * 1000
		}
		if scaled > 0 && scaled < 20000 {
			return domain.RiskLevelHigh
		}
	case (strings.Contains(lower, "hemoglobin") || lower == "hb") && val > 0 && val < 6.0:
		return domain.RiskLevelHigh
	}
	if existing >= domain.RiskLevelLow && existing <= domain.RiskLevelCritical {
		return existing
	}
	return domain.RiskLevelModerate
}

func mapScenarioByTest(pemeriksaan string, level domain.RiskLevel) string {
	if level == domain.RiskLevelLow {
		return "sc-06"
	}
	lower := strings.ToLower(pemeriksaan)
	switch {
	case strings.Contains(lower, "glukosa") || strings.Contains(lower, "gds"):
		return "sc-02"
	case strings.Contains(lower, "po2") || strings.Contains(lower, "pco2") || strings.Contains(lower, "ph"):
		return "sc-03"
	case strings.Contains(lower, "natrium") || strings.Contains(lower, "laktat"):
		return "sc-04"
	case strings.Contains(lower, "kalium") || strings.Contains(lower, "troponin") || strings.Contains(lower, "trombosit") || strings.Contains(lower, "hemoglobin"):
		return "sc-01"
	default:
		if level == domain.RiskLevelCritical {
			return "sc-01"
		}
		return "sc-05"
	}
}

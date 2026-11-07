package usecase

import (
	"errors"
	"time"

	"jih-careguide/backend/internal/domain"
	"jih-careguide/backend/internal/repository"
)

type LabUsecase interface {
	DispatchCriticalLab(report domain.LabReport) (*domain.PatientRoom, error)
	GetLabReports() ([]domain.LabReport, error)
}

type labUsecase struct {
	repo repository.ClinicalRepository
}

func NewLabUsecase(repo repository.ClinicalRepository) LabUsecase {
	return &labUsecase{repo: repo}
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

	// 1. Save lab audit report
	_ = u.repo.SaveLabReport(report)

	// 2. Sync to active patient room for nurse station
	roomID := "room-" + report.RoomNumber
	scenarioID := "sc-01"
	if report.RiskLevel == domain.RiskLevelHigh {
		scenarioID = "sc-02"
	}

	updatedRoom := domain.PatientRoom{
		ID:                       roomID,
		RoomNumber:               report.RoomNumber,
		WardName:                 report.WardName,
		PatientInitials:          report.PatientName,
		AgeGender:                "Dewasa",
		CurrentDiagnosis:         report.Layanan,
		ScenarioID:               scenarioID,
		RiskLevel:                report.RiskLevel,
		CriticalFlag:             report.Pemeriksaan + " " + report.Hasil + " " + report.Satuan + " (Kritis)",
		UrgentActionNeeded:       report.UrgentActionNeeded,
		DoctorStatus:             "Menunggu Konfirmasi DPJP",
		IndependentActionAllowed: report.IndependentActionAllowed,
		TimeElapsedMinutes:       1,
		NoLab:                    report.NoLab,
		AssignedNurse:            report.NamaPerawat,
		ReportedAt:               report.JamDilapor,
	}

	err := u.repo.SavePatientRoom(updatedRoom)
	if err != nil {
		return nil, err
	}

	return &updatedRoom, nil
}

func (u *labUsecase) GetLabReports() ([]domain.LabReport, error) {
	return u.repo.GetLabReports()
}

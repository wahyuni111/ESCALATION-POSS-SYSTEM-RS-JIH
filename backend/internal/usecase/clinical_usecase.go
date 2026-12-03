package usecase

import (
	"errors"

	"jih-careguide/backend/internal/domain"
	"jih-careguide/backend/internal/repository"
)

type ClinicalUsecase interface {
	GetAllRooms() ([]domain.PatientRoom, error)
	GetRoomByID(id string) (*domain.PatientRoom, error)
	RemoveRoom(id string) error
	ClearNormalRooms() (int, error)
	ResetRoomStatus(id string) (*domain.PatientRoom, error)
	ResetSystemData() error

	GetAllScenarios() ([]domain.Scenario, error)
	GetScenarioByID(id string) (*domain.Scenario, error)

	GetGuideline(scenarioID string) (*domain.GuidelineDetail, error)
}

type clinicalUsecase struct {
	repo repository.ClinicalRepository
}

func NewClinicalUsecase(repo repository.ClinicalRepository) ClinicalUsecase {
	return &clinicalUsecase{repo: repo}
}

func (u *clinicalUsecase) GetAllRooms() ([]domain.PatientRoom, error) {
	return u.repo.GetPatientRooms()
}

func (u *clinicalUsecase) GetRoomByID(id string) (*domain.PatientRoom, error) {
	if id == "" {
		return nil, errors.New("room id is required")
	}
	return u.repo.GetPatientRoomByID(id)
}

func (u *clinicalUsecase) RemoveRoom(id string) error {
	if id == "" {
		return errors.New("room id is required")
	}
	return u.repo.DeletePatientRoom(id)
}

func (u *clinicalUsecase) ClearNormalRooms() (int, error) {
	return u.repo.ClearNormalRooms()
}

func (u *clinicalUsecase) ResetRoomStatus(id string) (*domain.PatientRoom, error) {
	if id == "" {
		return nil, errors.New("room id is required")
	}
	return u.repo.ResetRoomStatus(id)
}

func (u *clinicalUsecase) ResetSystemData() error {
	return u.repo.ResetToSeed()
}

func (u *clinicalUsecase) GetAllScenarios() ([]domain.Scenario, error) {
	return u.repo.GetScenarios()
}

func (u *clinicalUsecase) GetScenarioByID(id string) (*domain.Scenario, error) {
	if id == "" {
		return nil, errors.New("scenario id is required")
	}
	return u.repo.GetScenarioByID(id)
}

func (u *clinicalUsecase) GetGuideline(scenarioID string) (*domain.GuidelineDetail, error) {
	if scenarioID == "" {
		scenarioID = "sc-01"
	}
	return u.repo.GetGuidelineByScenarioID(scenarioID)
}

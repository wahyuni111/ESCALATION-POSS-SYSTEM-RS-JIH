package http

import (
	"encoding/json"
	"net/http"
	"strings"

	"jih-careguide/backend/internal/domain"
	"jih-careguide/backend/internal/usecase"
	"jih-careguide/backend/pkg/response"
)

type ClinicalHandler struct {
	clinicalUsecase usecase.ClinicalUsecase
	labUsecase      usecase.LabUsecase
}

func NewClinicalHandler(cu usecase.ClinicalUsecase, lu usecase.LabUsecase) *ClinicalHandler {
	return &ClinicalHandler{
		clinicalUsecase: cu,
		labUsecase:      lu,
	}
}

// GET /api/v1/rooms
func (h *ClinicalHandler) HandleGetRooms(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet {
		response.Error(w, http.StatusMethodNotAllowed, "method not allowed")
		return
	}

	rooms, err := h.clinicalUsecase.GetAllRooms()
	if err != nil {
		response.Error(w, http.StatusInternalServerError, err.Error())
		return
	}

	response.JSON(w, http.StatusOK, true, "rooms fetched successfully", rooms)
}

// DELETE /api/v1/rooms/{id}
func (h *ClinicalHandler) HandleRoomByID(w http.ResponseWriter, r *http.Request) {
	id := strings.TrimPrefix(r.URL.Path, "/api/v1/rooms/")
	if id == "" {
		response.Error(w, http.StatusBadRequest, "room id is required")
		return
	}

	switch r.Method {
	case http.MethodGet:
		room, err := h.clinicalUsecase.GetRoomByID(id)
		if err != nil {
			response.Error(w, http.StatusNotFound, "room not found")
			return
		}
		response.JSON(w, http.StatusOK, true, "room fetched successfully", room)

	case http.MethodDelete:
		err := h.clinicalUsecase.RemoveRoom(id)
		if err != nil {
			response.Error(w, http.StatusInternalServerError, err.Error())
			return
		}
		response.JSON(w, http.StatusOK, true, "room deleted successfully", nil)

	default:
		response.Error(w, http.StatusMethodNotAllowed, "method not allowed")
	}
}

// GET /api/v1/scenarios
func (h *ClinicalHandler) HandleGetScenarios(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet {
		response.Error(w, http.StatusMethodNotAllowed, "method not allowed")
		return
	}

	scenarios, err := h.clinicalUsecase.GetAllScenarios()
	if err != nil {
		response.Error(w, http.StatusInternalServerError, err.Error())
		return
	}

	response.JSON(w, http.StatusOK, true, "scenarios fetched successfully", scenarios)
}

// GET /api/v1/guidelines?scenarioId=...
func (h *ClinicalHandler) HandleGetGuideline(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet {
		response.Error(w, http.StatusMethodNotAllowed, "method not allowed")
		return
	}

	scenarioID := r.URL.Query().Get("scenarioId")
	guideline, err := h.clinicalUsecase.GetGuideline(scenarioID)
	if err != nil {
		response.Error(w, http.StatusNotFound, err.Error())
		return
	}

	response.JSON(w, http.StatusOK, true, "guideline fetched successfully", guideline)
}

// POST /api/v1/lab/dispatch
func (h *ClinicalHandler) HandleLabDispatch(w http.ResponseWriter, r *http.Request) {
	switch r.Method {
	case http.MethodPost:
		var req domain.LabReport
		if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
			response.Error(w, http.StatusBadRequest, "invalid request payload: "+err.Error())
			return
		}

		updatedRoom, err := h.labUsecase.DispatchCriticalLab(req)
		if err != nil {
			response.Error(w, http.StatusBadRequest, err.Error())
			return
		}

		response.JSON(w, http.StatusCreated, true, "critical lab dispatched to ward", updatedRoom)

	case http.MethodGet:
		reports, err := h.labUsecase.GetLabReports()
		if err != nil {
			response.Error(w, http.StatusInternalServerError, err.Error())
			return
		}
		response.JSON(w, http.StatusOK, true, "lab reports fetched successfully", reports)

	default:
		response.Error(w, http.StatusMethodNotAllowed, "method not allowed")
	}
}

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

func (h *ClinicalHandler) HandleHealth(w http.ResponseWriter, r *http.Request) { //get api 
	if r.Method != http.MethodGet {
		response.Error(w, http.StatusMethodNotAllowed, "method not allowed")
		return
	}

	mlReady := h.labUsecase.IsMLReady()
	response.JSON(w, http.StatusOK, true, "RS JIH Purwokerto CDSS API is healthy", map[string]any{
		"service":              "jih-careguide-backend",
		"status":               "running",
		"version":              "1.1.0",
		"ml_service_connected": mlReady,
	})
}

// POST /api/v1/predict
func (h *ClinicalHandler) HandlePredictLabRisk(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		response.Error(w, http.StatusMethodNotAllowed, "method not allowed")
		return
	}

	var req domain.LabReport
	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		response.Error(w, http.StatusBadRequest, "invalid request payload: "+err.Error())
		return
	}

	prediction, err := h.labUsecase.PredictLabRisk(req)
	if err != nil {
		response.Error(w, http.StatusBadRequest, err.Error())
		return
	}

	response.JSON(w, http.StatusOK, true, "risk classification predicted successfully", prediction)
}

// GET /api/v1/ml/metrics
func (h *ClinicalHandler) HandleGetMLMetrics(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet {
		response.Error(w, http.StatusMethodNotAllowed, "method not allowed")
		return
	}

	report, err := h.labUsecase.GetMLMetricsReport()
	if err != nil {
		response.Error(w, http.StatusNotFound, err.Error())
		return
	}

	response.JSON(w, http.StatusOK, true, "ml metrics fetched successfully", report)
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

// GET/DELETE /api/v1/rooms/{id} dan POST /api/v1/rooms/clear-normal | /api/v1/rooms/{id}/normalize
func (h *ClinicalHandler) HandleRoomByID(w http.ResponseWriter, r *http.Request) {
	path := strings.TrimPrefix(r.URL.Path, "/api/v1/rooms/")
	if path == "" {
		response.Error(w, http.StatusBadRequest, "room id is required")
		return
	}

	if path == "clear-normal" {
		if r.Method != http.MethodPost {
			response.Error(w, http.StatusMethodNotAllowed, "method not allowed")
			return
		}
		removed, err := h.clinicalUsecase.ClearNormalRooms()
		if err != nil {
			response.Error(w, http.StatusInternalServerError, err.Error())
			return
		}
		response.JSON(w, http.StatusOK, true, "normal rooms cleared", map[string]int{"removed": removed})
		return
	}

	if strings.HasSuffix(path, "/normalize") {
		if r.Method != http.MethodPost {
			response.Error(w, http.StatusMethodNotAllowed, "method not allowed")
			return
		}
		id := strings.TrimSuffix(path, "/normalize")
		room, err := h.clinicalUsecase.ResetRoomStatus(id)
		if err != nil {
			response.Error(w, http.StatusNotFound, err.Error())
			return
		}
		response.JSON(w, http.StatusOK, true, "room normalized to level 1", room)
		return
	}

	id := strings.TrimSuffix(path, "/")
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

// DELETE /api/v1/lab/dispatch/{id}?resetRoom=true|false
func (h *ClinicalHandler) HandleLabDispatchByID(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodDelete {
		response.Error(w, http.StatusMethodNotAllowed, "method not allowed")
		return
	}

	id := strings.TrimSuffix(strings.TrimPrefix(r.URL.Path, "/api/v1/lab/dispatch/"), "/")
	if id == "" {
		response.Error(w, http.StatusBadRequest, "lab report id is required")
		return
	}

	resetRoom := r.URL.Query().Get("resetRoom") != "false"
	if err := h.labUsecase.DeleteLabReport(id, resetRoom); err != nil {
		response.Error(w, http.StatusNotFound, err.Error())
		return
	}

	response.JSON(w, http.StatusOK, true, "lab report deleted successfully", nil)
}

// POST /api/v1/reset
func (h *ClinicalHandler) HandleResetSystem(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		response.Error(w, http.StatusMethodNotAllowed, "method not allowed")
		return
	}

	if err := h.clinicalUsecase.ResetSystemData(); err != nil {
		response.Error(w, http.StatusInternalServerError, err.Error())
		return
	}

	rooms, err := h.clinicalUsecase.GetAllRooms()
	if err != nil {
		response.Error(w, http.StatusInternalServerError, err.Error())
		return
	}
	reports, err := h.labUsecase.GetLabReports()
	if err != nil {
		response.Error(w, http.StatusInternalServerError, err.Error())
		return
	}

	response.JSON(w, http.StatusOK, true, "system data reset to MIMIC-IV seed", map[string]any{
		"rooms":      rooms,
		"labRecords": reports,
	})
}

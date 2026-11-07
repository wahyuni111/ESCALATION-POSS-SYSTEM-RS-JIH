package http

import (
	"net/http"
	"strings"

	"jih-careguide/backend/pkg/response"
)

func NewRouter(handler *ClinicalHandler) http.Handler {
	mux := http.NewServeMux()

	// Health check
	mux.HandleFunc("/api/v1/health", func(w http.ResponseWriter, r *http.Request) {
		response.JSON(w, http.StatusOK, true, "RS JIH Purwokerto CDSS API is healthy", map[string]string{
			"service": "jih-careguide-backend",
			"status":  "running",
			"version": "1.0.0",
		})
	})

	// Rooms API
	mux.HandleFunc("/api/v1/rooms", handler.HandleGetRooms)
	mux.HandleFunc("/api/v1/rooms/", handler.HandleRoomByID)

	// Scenarios & Guidelines
	mux.HandleFunc("/api/v1/scenarios", handler.HandleGetScenarios)
	mux.HandleFunc("/api/v1/guidelines", handler.HandleGetGuideline)

	// Lab Dispatch LIS API
	mux.HandleFunc("/api/v1/lab/dispatch", handler.HandleLabDispatch)

	// Custom 404 for unmatched /api routes
	var rootHandler http.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if strings.HasPrefix(r.URL.Path, "/api/") {
			mux.ServeHTTP(w, r)
			return
		}
		response.Error(w, http.StatusNotFound, "route not found")
	})

	return LoggingMiddleware(CorsMiddleware(rootHandler))
}

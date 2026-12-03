package main

import (
	"log"
	"net/http"
	"os"

	delivery "jih-careguide/backend/internal/delivery/http"
	"jih-careguide/backend/internal/mlclient"
	"jih-careguide/backend/internal/repository"
	"jih-careguide/backend/internal/usecase"
)

func main() {
	port := os.Getenv("PORT")
	if port == "" {
		port = "8080"
	}

	mlServiceURL := os.Getenv("ML_SERVICE_URL")
	if mlServiceURL == "" {
		mlServiceURL = "http://127.0.0.1:8000"
	}

	// 1. Initialize Repository & ML Client Gateway
	repo := repository.NewInMemoryRepository()
	mlClient := mlclient.NewHTTPMLPredictor(mlServiceURL)

	// 2. Initialize Use Cases (Business Logic)
	clinicalUsecase := usecase.NewClinicalUsecase(repo)
	labUsecase := usecase.NewLabUsecase(repo, mlClient)

	// 3. Initialize HTTP Handlers
	handler := delivery.NewClinicalHandler(clinicalUsecase, labUsecase)

	// 4. Initialize Router with Middleware
	router := delivery.NewRouter(handler)

	log.Printf("==================================================")
	log.Printf("  RS JIH Purwokerto - CDSS Golang Clean API")
	log.Printf("  Server listening on http://localhost:%s", port)
	log.Printf("  ML Service target : %s", mlServiceURL)
	log.Printf("  Health check      : http://localhost:%s/api/v1/health", port)
	log.Printf("==================================================")

	if err := http.ListenAndServe(":"+port, router); err != nil {
		log.Fatalf("Failed to start server: %v", err)
	}
}

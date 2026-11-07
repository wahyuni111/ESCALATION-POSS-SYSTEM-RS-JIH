package main

import (
	"log"
	"net/http"
	"os"

	delivery "jih-careguide/backend/internal/delivery/http"
	"jih-careguide/backend/internal/repository"
	"jih-careguide/backend/internal/usecase"
)

func main() {
	port := os.Getenv("PORT")
	if port == "" {
		port = "8080"
	}

	// 1. Initialize Repository (In-Memory / Database Gateway)
	repo := repository.NewInMemoryRepository()

	// 2. Initialize Use Cases (Business Logic)
	clinicalUsecase := usecase.NewClinicalUsecase(repo)
	labUsecase := usecase.NewLabUsecase(repo)

	// 3. Initialize HTTP Handlers
	handler := delivery.NewClinicalHandler(clinicalUsecase, labUsecase)

	// 4. Initialize Router with Middleware
	router := delivery.NewRouter(handler)

	log.Printf("==================================================")
	log.Printf("  RS JIH Purwokerto - CDSS Golang Clean API")
	log.Printf("  Server listening on http://localhost:%s", port)
	log.Printf("  Health check: http://localhost:%s/api/v1/health", port)
	log.Printf("==================================================")

	if err := http.ListenAndServe(":"+port, router); err != nil {
		log.Fatalf("Failed to start server: %v", err)
	}
}

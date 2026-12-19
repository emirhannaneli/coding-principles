package main

import (
	"log"
	"net/http"
	"time"

	"shop/internal/db"
	"shop/internal/httpapi"
	"shop/internal/order"
)

func main() {
	conn, err := db.Open(":memory:")
	if err != nil {
		log.Fatalf("open database: %v", err)
	}
	defer func() {
		_ = conn.Close()
	}()

	repo := order.NewRepository(conn)
	svc := order.NewService(repo)
	handler := httpapi.NewHandler(svc)

	srv := &http.Server{
		Addr:              ":8080",
		Handler:           handler,
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       10 * time.Second,
		WriteTimeout:      10 * time.Second,
		IdleTimeout:       60 * time.Second,
	}

	log.Printf("listening on %s", srv.Addr)
	if err := srv.ListenAndServe(); err != nil && err != http.ErrServerClosed {
		log.Fatalf("server error: %v", err)
	}
}

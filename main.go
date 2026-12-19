package main

import (
	"database/sql"
	"log"
	"net/http"
	"os"

	"github.com/Yishen1011/http_servers/handlers"
	"github.com/Yishen1011/http_servers/internal/database"
	"github.com/joho/godotenv"
	_ "github.com/lib/pq"
)

func main(){
	const filepathRoot = "."
	const port = "8080"

	godotenv.Load()
	dbURL := os.Getenv("DB_URL")
	if dbURL == "" {
		log.Fatal("DB_URL must be set")
	}
	dbConn, err := sql.Open("postgres", dbURL)
	if err != nil {
		log.Fatalf("Error opening dbURL: %s", err)
    }

	platform := os.Getenv("PLATFORM")
	if platform == "" {
		log.Fatal("In .env file PLATFORM must be set")
	}

	jwt_secret := os.Getenv("JWT_SECRET")
	if jwt_secret == "" {
		log.Fatal("In .env file JWT_SECRET must be set")
	}

	polka_key := os.Getenv("POLKA_KEY")
	if polka_key == "" {
		log.Fatal("In .env file POLKA_KEY must be set")
	}

	dbQueries := database.New(dbConn)

	apiCfg := handlers.NewAPIConfig(dbQueries, platform, jwt_secret, polka_key)

	srvMux := http.NewServeMux()
	handler := http.StripPrefix("/app", http.FileServer(http.Dir(filepathRoot)))
	srvMux.Handle("/app/", apiCfg.MiddlewareMetricsInc(handler))

	srvMux.HandleFunc("GET /api/healthz", handlers.HandlerReadiness)
	srvMux.HandleFunc("GET /admin/metrics", apiCfg.HandlerMetrics)
	srvMux.HandleFunc("POST /admin/reset", apiCfg.HandlerReset)
	srvMux.HandleFunc("POST /api/users", apiCfg.HandlerCreateUser)
	srvMux.HandleFunc("POST /api/chirps", apiCfg.HandlerCreateChirp)
	srvMux.HandleFunc("GET /api/chirps", apiCfg.HandlerListChirps)
	srvMux.HandleFunc("GET /api/chirps/{chirpID}", apiCfg.HandlerGetChirp)
	srvMux.HandleFunc("POST /api/login", apiCfg.HandlerLogin)
	srvMux.HandleFunc("POST /api/refresh", apiCfg.HandlerRefreshToken)
	srvMux.HandleFunc("POST /api/revoke", apiCfg.HandlerRevokeToken)
	srvMux.HandleFunc("PUT /api/users", apiCfg.HandlerUpdateUserPW)
	srvMux.HandleFunc("DELETE /api/chirps/{chirpID}", apiCfg.HandlerDeleteChirpFromID)
	srvMux.HandleFunc("POST /api/polka/webhooks", apiCfg.HandlerUpdateUserChirpyRed)

	srv := &http.Server{
		Handler: srvMux,
		Addr: ":" + port,
	}

	log.Printf("Serving files from %s on port: %s\n", filepathRoot, port)
	log.Fatal(srv.ListenAndServe())
}

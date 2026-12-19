package handlers

import (
	"sync/atomic"

	"github.com/Yishen1011/http_servers/internal/database"
)

// APIConfig holds the shared state every handler needs.
type APIConfig struct {
	fileserverHits atomic.Int32
	db             *database.Queries
	platform       string
	jwtSecret      string
	polkaKey       string
}

func NewAPIConfig(db *database.Queries, platform, jwtSecret, polkaKey string) *APIConfig {
	return &APIConfig{
		db:        db,
		platform:  platform,
		jwtSecret: jwtSecret,
		polkaKey:  polkaKey,
	}
}

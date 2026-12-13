# Chirpy HTTP Server

![Go](https://img.shields.io/badge/Go-1.26.2-00ADD8?style=for-the-badge&logo=go&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-required-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
[![CI](https://github.com/Yishen1011/http_servers/actions/workflows/ci.yml/badge.svg)](https://github.com/Yishen1011/http_servers/actions/workflows/ci.yml)

A small Go HTTP API for a Chirpy-style social app. It serves static files, manages users, authenticates requests with JWTs, stores chirps in PostgreSQL, and supports refresh tokens plus a webhook-driven user upgrade flow.

## Author

Yishen Wong

## Why Care?

This project is a practical example of building a backend HTTP server in Go without a heavy framework. It demonstrates:

- Clean HTTP routing with Go's standard `net/http` package
- PostgreSQL persistence with generated `sqlc` query code
- Password hashing with Argon2id
- JWT access tokens and long-lived refresh tokens
- Protected endpoints for creating, updating, and deleting resources
- Database migrations using Goose-style SQL migration files

## Features

| Area | What it does |
| --- | --- |
| Static app | Serves files from `/app/` |
| Health check | Exposes `GET /api/healthz` |
| Users | Create users, log in, and update credentials |
| Chirps | Create, list, filter, sort, fetch, and delete chirps |
| Auth | Uses bearer JWTs and refresh tokens |
| Admin | Tracks file server hits and supports dev reset |
| Webhooks | Handles Polka upgrade events for Chirpy Red users |

## Requirements

Install these before running the project:

- Go `1.26.2` or newer
- PostgreSQL
- Goose migration CLI
- `sqlc` only if you plan to regenerate database code after changing SQL

## Install Dependencies

Clone the repository and download Go modules:

```bash
git clone https://github.com/Yishen1011/http_servers.git
cd http_servers
go mod download
```

Install the required migration tool:

```bash
go install github.com/pressly/goose/v3/cmd/goose@latest
```

Optional, for regenerating files in `internal/database` after SQL changes:

```bash
go install github.com/sqlc-dev/sqlc/cmd/sqlc@latest
```

## Configure Environment

Create a `.env` file in the project root:

```env
DB_URL=postgres://postgres:postgres@localhost:5432/chirpy?sslmode=disable
PLATFORM=dev
JWT_SECRET=replace-with-a-long-random-secret
POLKA_KEY=replace-with-your-polka-api-key
```

Environment variables used by the server:

| Variable | Purpose |
| --- | --- |
| `DB_URL` | PostgreSQL connection string |
| `PLATFORM` | Runtime environment; use `dev` for local development |
| `JWT_SECRET` | Secret used to sign and validate JWTs |
| `POLKA_KEY` | API key used to validate Polka webhook requests |

## Set Up the Database

Create a PostgreSQL database:

```bash
createdb chirpy
```

Run migrations from the project root:

```bash
goose -dir sql/schema postgres "$DB_URL" up
```

If you changed SQL queries or schema and need to regenerate Go database code:

```bash
sqlc generate
```

## Run the Project

Start the server:

```bash
go run .
```

The server listens on:

```text
http://localhost:8080
```

Open the static app at:

```text
http://localhost:8080/app/
```

## API Overview

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/healthz` | Health check |
| `POST` | `/api/users` | Create a user |
| `POST` | `/api/login` | Log in and receive tokens |
| `PUT` | `/api/users` | Update authenticated user's email/password |
| `POST` | `/api/chirps` | Create an authenticated chirp |
| `GET` | `/api/chirps` | List chirps; supports `author_id` and `sort` query params |
| `GET` | `/api/chirps/{chirpID}` | Fetch one chirp |
| `DELETE` | `/api/chirps/{chirpID}` | Delete your own chirp |
| `POST` | `/api/refresh` | Exchange a refresh token for a new JWT |
| `POST` | `/api/revoke` | Revoke a refresh token |
| `GET` | `/admin/metrics` | View file server hit count |
| `POST` | `/admin/reset` | Reset development data |
| `POST` | `/api/polka/webhooks` | Handle Polka upgrade webhook |

## Example Requests

Create a user:

```bash
curl -X POST http://localhost:8080/api/users \
  -H "Content-Type: application/json" \
  -d '{"email":"bird@example.com","password":"secret-password"}'
```

Log in:

```bash
curl -X POST http://localhost:8080/api/login \
  -H "Content-Type: application/json" \
  -d '{"email":"bird@example.com","password":"secret-password"}'
```

Create a chirp with the returned JWT:

```bash
curl -X POST http://localhost:8080/api/chirps \
  -H "Authorization: Bearer YOUR_JWT" \
  -H "Content-Type: application/json" \
  -d '{"body":"hello from chirpy"}'
```

## Project Structure

```text
.
|-- main.go                  # Server setup and routes
|-- handler_*.go             # HTTP handlers
|-- internal/auth            # Password, JWT, and token helpers
|-- internal/database        # sqlc-generated database package
|-- sql/schema               # Goose migrations
|-- sql/queries              # sqlc query definitions
|-- index.html               # Static app entry point
`-- assets                   # Static assets
```

## Testing

Run the test suite:

```bash
go test ./...
```

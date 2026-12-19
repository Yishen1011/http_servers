# API Example Requests

Copy-and-paste `curl` examples for every endpoint, with sample responses. For an overview of the endpoints and how authentication works, see the [README](README.md#api-overview).

- [Chirpy API (port 8080)](#chirpy-api-port-8080)
- [Spam scorer (port 8000)](#spam-scorer-port-8000)

## Chirpy API (port 8080)

The examples assume the server is on `localhost:8080`. Several of them reuse tokens and IDs from earlier steps, so set these shell variables as you go:

```bash
BASE=http://localhost:8080
```

### `GET /api/healthz`

```bash
curl -i $BASE/api/healthz
```

Response `200 OK` (plain text):

```text
OK
```

### `POST /api/users`: create a user

```bash
curl -X POST $BASE/api/users \
  -H "Content-Type: application/json" \
  -d '{"email":"bird@example.com","password":"secret-password"}'
```

Response `201 Created`:

```json
{
  "id": "3f1c2b9e-8a4d-4c1e-9b6a-2d7e5f0a1b23",
  "created_at": "2026-12-13T10:00:00Z",
  "updated_at": "2026-12-13T10:00:00Z",
  "email": "bird@example.com",
  "is_chirpy_red": false
}
```

### `POST /api/login`: log in

```bash
curl -X POST $BASE/api/login \
  -H "Content-Type: application/json" \
  -d '{"email":"bird@example.com","password":"secret-password"}'
```

Response `200 OK`:

```json
{
  "id": "3f1c2b9e-8a4d-4c1e-9b6a-2d7e5f0a1b23",
  "created_at": "2026-12-13T10:00:00Z",
  "updated_at": "2026-12-13T10:00:00Z",
  "email": "bird@example.com",
  "is_chirpy_red": false,
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "5b0f8e3c9d..."
}
```

A wrong email or password returns `401 Unauthorized`.

Save the values for the next steps (or copy them by hand):

```bash
TOKEN="paste the token value"
REFRESH="paste the refresh_token value"
USER_ID="paste the id value"
```

### `PUT /api/users`: update email and password

Both fields are required: the request replaces the email and the password together.

```bash
curl -X PUT $BASE/api/users \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"email":"new-bird@example.com","password":"new-password"}'
```

Response `200 OK`: the updated user, in the same shape as `POST /api/users`. A missing or invalid JWT returns `401`.

### `POST /api/chirps`: create a chirp

```bash
curl -X POST $BASE/api/chirps \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"body":"What a kerfuffle today!"}'
```

Response `201 Created`:

```json
{
  "id": "9a8b7c6d-1e2f-4a3b-8c9d-0e1f2a3b4c5d",
  "created_at": "2026-12-13T10:05:00Z",
  "updated_at": "2026-12-13T10:05:00Z",
  "body": "What a **** today!",
  "user_id": "3f1c2b9e-8a4d-4c1e-9b6a-2d7e5f0a1b23"
}
```

Rules:

- The body can be at most 140 characters; longer chirps return `400 Bad Request`.
- The words `kerfuffle`, `sharbert`, and `fornax` (any case) are replaced with `****`.

```bash
CHIRP_ID="paste the id value"
```

### `GET /api/chirps`: list chirps

All chirps, oldest first:

```bash
curl $BASE/api/chirps
```

One author's chirps, newest first:

```bash
curl "$BASE/api/chirps?author_id=$USER_ID&sort=desc"
```

| Query parameter | Values | Default |
| --- | --- | --- |
| `author_id` | A user UUID | All authors |
| `sort` | `asc` or `desc`, by `created_at` | `asc` |

Response `200 OK`: an array of chirps (empty `[]` if none). An invalid `author_id` or `sort` value returns `400`.

```json
[
  {
    "id": "9a8b7c6d-1e2f-4a3b-8c9d-0e1f2a3b4c5d",
    "created_at": "2026-12-13T10:05:00Z",
    "updated_at": "2026-12-13T10:05:00Z",
    "body": "What a **** today!",
    "user_id": "3f1c2b9e-8a4d-4c1e-9b6a-2d7e5f0a1b23"
  }
]
```

### `GET /api/chirps/{chirpID}`: fetch one chirp

```bash
curl $BASE/api/chirps/$CHIRP_ID
```

Response `200 OK`: a single chirp object. An unknown ID returns `404 Not Found`.

### `DELETE /api/chirps/{chirpID}`: delete a chirp

```bash
curl -i -X DELETE $BASE/api/chirps/$CHIRP_ID \
  -H "Authorization: Bearer $TOKEN"
```

| Status | Meaning |
| --- | --- |
| `204 No Content` | Deleted |
| `401 Unauthorized` | Missing or invalid JWT |
| `403 Forbidden` | The chirp belongs to another user |
| `404 Not Found` | No chirp with that ID |

### `POST /api/refresh`: get a new access token

Send the **refresh token**, not the JWT:

```bash
curl -X POST $BASE/api/refresh \
  -H "Authorization: Bearer $REFRESH"
```

Response `200 OK`:

```json
{ "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..." }
```

An unknown, expired, or revoked refresh token returns `401`.

### `POST /api/revoke`: revoke a refresh token

```bash
curl -i -X POST $BASE/api/revoke \
  -H "Authorization: Bearer $REFRESH"
```

Response `204 No Content`. After this, `POST /api/refresh` with the same token returns `401`.

### `POST /api/polka/webhooks`: Polka upgrade event

Polka, the payment provider, calls this endpoint when a user upgrades. To simulate it:

```bash
curl -i -X POST $BASE/api/polka/webhooks \
  -H "Authorization: ApiKey $POLKA_KEY" \
  -H "Content-Type: application/json" \
  -d "{\"event\":\"user.upgraded\",\"data\":{\"user_id\":\"$USER_ID\"}}"
```

| Status | Meaning |
| --- | --- |
| `204 No Content` | User upgraded to Chirpy Red, or the event was not `user.upgraded` and was ignored |
| `400 Bad Request` | `user_id` is not a valid UUID |
| `401 Unauthorized` | Missing or wrong API key |
| `404 Not Found` | No user with that ID |

The next login for that user returns `"is_chirpy_red": true`.

### `GET /admin/metrics`: hit counter

```bash
curl $BASE/admin/metrics
```

Response `200 OK` (HTML):

```html
<html><body><h1>Welcome, Chirpy Admin</h1><p>Chirpy has been visited 3 times!</p></body></html>
```

The counter goes up on every request under `/app/` and is kept in memory, so it restarts at 0 when the server restarts.

### `POST /admin/reset`: reset development data

```bash
curl -X POST $BASE/admin/reset
```

With `PLATFORM=dev`, returns `200 OK` with `Database reset to initial state.`, deletes every user (their chirps and refresh tokens go with them), and sets the hit counter to 0. On any other platform it returns `403 Forbidden`.

## Spam scorer (port 8000)

The spam scorer has no authentication. To start it, see [DOCKER_AND_ML.md](DOCKER_AND_ML.md#run-with-docker).

### `GET /healthz`

```bash
curl http://localhost:8000/healthz
```

Response `200 OK`:

```json
{ "status": "ok" }
```

### `POST /score`

```bash
curl -X POST http://localhost:8000/score \
  -H "Content-Type: application/json" \
  -d '{"text":"free money click now"}'
```

Response `200 OK`:

```json
{ "spam": 0.96 }
```

A normal post:

```bash
curl -X POST http://localhost:8000/score \
  -H "Content-Type: application/json" \
  -d '{"text":"my code finally compiles"}'
```

```json
{ "spam": 0.08 }
```

Exact numbers can change slightly whenever the model is retrained.

Rules for `text`:

- Leading and trailing spaces are removed first.
- It must then be 1 to 140 characters, the same limit as a chirp.
- Empty text, whitespace-only text, text over 140 characters, or a missing `text` field returns `422 Unprocessable Entity`, in FastAPI's standard error format:

```bash
curl -i -X POST http://localhost:8000/score \
  -H "Content-Type: application/json" \
  -d '{"text":"   "}'
```

```json
{
  "detail": [
    {
      "type": "string_too_short",
      "loc": ["body", "text"],
      "msg": "String should have at least 1 character",
      "...": "..."
    }
  ]
}
```

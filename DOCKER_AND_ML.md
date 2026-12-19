# Docker, ML, and CI

This guide covers everything around the Go API: the Docker setup, the machine-learning spam scorer, the integration tests, and the GitHub Actions pipeline. For installing the API and calling its endpoints, see the main [README](README.md).

- [Docker](#docker)
- [ML spam scorer](#ml-spam-scorer)
- [Testing](#testing)
- [CI](#ci)

## Docker

### Why it exists

Running the project by hand needs Go, a PostgreSQL server, a database created by hand, the Goose CLI, and a Python environment for the spam scorer, all installed and set up in the right order. The Docker setup does all of that with one command:

- **Same environment everywhere.** Every part runs in a pinned image (Go 1.26.2, Alpine 3.22, Postgres 18, Goose v3.30.2, Python 3.12.16), so the project behaves the same on any machine.
- **Correct startup order.** Compose starts Postgres, waits until it's healthy, runs the migrations, and starts the API only after the migrations succeed.
- **Real integration tests.** The `tests` service runs the pytest suite over HTTP against the real API, database, and spam scorer. CI runs the same command, so a test that passes locally should pass in GitHub Actions.
- **Small, safer images.** The API image is a multi-stage build: Go compiles a static binary in the first stage, and the final Alpine image contains only that binary, `index.html`, and `assets/`. Both the API and the spam scorer run as non-root users.

### Services in `compose.yaml`

| Service | Built from | Port | Role |
| --- | --- | --- | --- |
| `db` | `postgres:18` image | Internal only (`db:5432`) | Database `mydb` (user and password `postgres`), stored in the `db-data` volume |
| `migrate` | `Dockerfile.goose` | None | Runs `goose up` on `sql/schema`, then exits |
| `api` | `Dockerfile` | `localhost:8080` | The Go API, with a health check on `/api/healthz` |
| `ml` | `ml/Dockerfile` | `localhost:8000` | The spam scorer, with a health check on `/healthz` |
| `tests` | `tests/Dockerfile.tests` | None | Runs pytest against `http://api:8080` and `http://ml:8000`. Only starts when asked for (`test` profile) |

Startup order: `db` (healthy) → `migrate` (completed) → `api`. The `ml` service doesn't need the database, so it starts on its own. `tests` waits until both `api` and `ml` are healthy.

### Configure

Compose reads `.env` in the project root to fill in `DB_URL`, `PLATFORM`, `JWT_SECRET`, and `POLKA_KEY`. Inside Docker, the database host is `db` and the database name is `mydb`, so `DB_URL` differs from the one used without Docker:

```env
DB_URL=postgres://postgres:postgres@db:5432/mydb?sslmode=disable
PLATFORM=dev
JWT_SECRET=replace-with-a-long-random-secret
POLKA_KEY=replace-with-your-polka-api-key
```

The quickest way to get a working file is `cp ci.env .env`. If you also run the API without Docker, keep that `.env` separate, or switch `DB_URL` between `localhost` and `db` as needed. The `ml` service doesn't use any of these variables.

### Run the stack

```bash
docker compose up --build
```

Add `-d` to run in the background. Once `api` and `ml` report healthy:

```bash
curl http://localhost:8080/api/healthz     # OK
curl http://localhost:8000/healthz         # {"status":"ok"}
```

All the [API example requests](README.md#example-requests) in the main README work unchanged against this stack.

### Useful commands

```bash
docker compose ps                                   # service status and health
docker compose logs -f api                          # follow API logs (or: ml)
docker compose up --build ml                        # start only the spam scorer
docker compose exec db psql -U postgres -d mydb     # open a SQL shell in the database
docker compose run --rm migrate status              # show which migrations are applied
docker compose down                                 # stop and remove containers (data is kept)
docker compose down -v                              # also delete the database volume
```

### Troubleshooting

- **Port 8080 or 8000 is already in use:** stop any `go run .` or `uvicorn` process, or change the port mapping in `compose.yaml` (for example `"8081:8080"`).
- **`api` exits with "... must be set":** a variable is missing from `.env`.
- **`migrate` fails to connect:** check that `DB_URL` uses host `db` and database `mydb`.
- **`ml` image build fails at `RUN python train.py`:** the model failed its sanity check (see [How it works](#how-it-works)). Check recent changes to `sample_data.py` or `train.py`.
- **Schema looks out of date after adding a migration:** run `docker compose up --build` again; `migrate` applies new migrations on every start.
- **Start from an empty database:** `docker compose down -v`, then `docker compose up --build`.

## ML spam scorer

### What it's for

Chirpy accepts short public posts, so it's a target for spam: phishing links, fake prizes, "make $5,000 a week" schemes. The spam scorer is a small separate service that takes a piece of text and returns the probability, from 0 to 1, that it's spam.

It's built as its own service instead of inside the Go API for two reasons:

- The Python ML ecosystem (scikit-learn) is the practical choice for training and running the model, while the API stays in Go.
- The model can be retrained, scaled, or replaced without rebuilding or redeploying the API.

**Current status:** the scorer runs as a standalone service, is part of the Compose stack, and is covered by integration tests. The Go API doesn't call it yet, so chirps aren't scored or blocked automatically. A natural next step is to call `POST /score` from `POST /api/chirps` and reject or flag chirps above a threshold.

### How it works

| Part | Details |
| --- | --- |
| Model | scikit-learn `Pipeline`: `TfidfVectorizer()` turns text into word weights, then `LogisticRegression(alpha=0.1)` outputs a spam probability |
| Training data | `ml/sample_data.py`: 240 hand-written, labelled sentences (120 spam, 120 normal posts, called "ham") |
| Training | `ml/train.py` fits the model and saves it to `model.joblib` |
| Serving | `ml/app.py` is a FastAPI app. It loads the model once at startup and answers `POST /score` |

**The model is trained during the Docker build** (`RUN python train.py` in `ml/Dockerfile`). Because of that:

- `model.joblib` is never committed (it's in `.gitignore` and `ml/.dockerignore`). Every image build produces a fresh model from the code and data in the repo.
- `train.py` runs a **sanity check** before saving: "free money click now" must score more than 0.2 higher than "see you at lunch tomorrow". If not, the script fails, so the image build fails. A broken model can't be shipped, and in CI that failure blocks the pull request.

### Known limitations

- 240 sentences is a very small dataset. Treat the scorer as a demo of the full pipeline (data → training → serving → tests → CI), not a production spam filter.
- The model looks at which words appear, not at what the text means, so spam that avoids typical spam words can be missed.

### Endpoints

The service listens on port **8000**. No authentication.

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/healthz` | Health check |
| `POST` | `/score` | Spam probability for a text |

#### `GET /healthz`

```bash
curl http://localhost:8000/healthz
```

Response `200 OK`:

```json
{ "status": "ok" }
```

#### `POST /score`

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

The service doesn't decide what counts as spam. It only returns the score, and the caller picks a threshold (0.5 is a reasonable starting point).

FastAPI also serves interactive API docs at `http://localhost:8000/docs`.

### Run with Docker

As part of the full stack, `docker compose up --build` starts it automatically. To run only the spam scorer:

```bash
docker compose up --build ml
```

Or with plain Docker:

```bash
docker build -t chirpy-ml ./ml
docker run --rm -p 8000:8000 chirpy-ml
```

To inspect the image:

```bash
docker image ls chirpy-ml           # about 560 MB
docker run --rm chirpy-ml id        # runs as the non-root user "chirpy"
```

### Run with local Python

Needs Python 3.12 or newer. Run from the `ml/` folder, because the app imports `config.py` from there:

```bash
cd ml
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python train.py                    # creates ml/model.joblib
uvicorn app:app --reload --port 8000
```

`MODEL_PATH` sets where the model file is saved and loaded. It defaults to `model.joblib` next to `config.py`.

### Change the model

1. Add sentences to `SPAM` or `HAM` in `sample_data.py`, or change `build_pipeline()` in `train.py`.
2. Run `python train.py` to make sure the sanity check still passes.
3. Rebuild the image (`docker compose up --build ml`) and run the integration tests.

## Testing

### What's covered

| File | Tests |
| --- | --- |
| `tests/test_api.py` | Health check, static app, login and tokens, wrong password, bad-word filter, 140/141-character chirp limits, filtering and sorting by author, refresh and revoke, deleting another user's chirp, invalid JWTs, Polka webhook with a valid and an invalid key |
| `tests/test_ml.py` | Health check, spam scores higher than normal text, score is between 0 and 1, empty and whitespace-only text rejected, 140 characters accepted, 141 characters rejected |
| `internal/auth/auth_test.go` | Go unit tests for hashing, JWTs, and header parsing. Run with `go test ./...` |

The API tests call `POST /admin/reset` first, so they need `PLATFORM=dev` and they **delete all data** in the database they point at.

### Run the integration tests in Docker

```bash
docker compose run --rm --build tests
```

This builds the images, starts `db`, `migrate`, `api`, and `ml` if they aren't running, waits for `api` and `ml` to be healthy, and runs pytest. No local Python setup is needed.

To use exactly the values CI uses instead of your `.env`:

```bash
docker compose --env-file ci.env run --rm --build tests
```

### Optional: run the integration tests with local Python

Useful for quick runs while editing tests, without rebuilding the test image. It needs Python 3.12 or newer, plus the API and the spam scorer already running, either with `docker compose up` or locally.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r tests/requirements.txt
```

The tests read three environment variables:

| Variable | Purpose | Default |
| --- | --- | --- |
| `BASE_URL` | Where the Go API is running | `http://localhost:8080` |
| `ML_URL` | Where the spam scorer is running | `http://localhost:8000` |
| `POLKA_KEY` | Must match the API's `POLKA_KEY`, for the webhook tests | None |

```bash
export POLKA_KEY=replace-with-your-polka-api-key   # same value as in .env
pytest tests                        # everything
pytest tests/test_api.py            # only the Go API (spam scorer not needed)
pytest tests/test_ml.py             # only the spam scorer (API not needed)
pytest tests -k test_refresh_and_revoke   # a single test
```

## CI

CI (continuous integration) means every change is automatically built and tested before it can be merged. This project uses GitHub Actions for that.

### GitHub Actions

`.github/workflows/ci.yml` runs:

- on every **pull request**, and again on each new commit pushed to an open pull request
- on every **push to `main`**, which happens after a pull request is merged

It has two jobs:

1. **Go unit tests:** `go test -race -v ./...` in a `golang:1.26.2` container.
2. **Docker integration tests:** runs only after the unit tests pass. On a fresh `ubuntu-latest` machine it runs `docker compose run --rm --build tests` with `ci.env`. That builds every image, including the spam scorer, so the model is trained and must pass its sanity check. It then starts the stack and runs all the pytest tests. If a step fails, it prints the API logs. It always tears the stack down afterwards with `docker compose down -v`, and it times out after 15 minutes.

`ci.env` holds placeholder values that exist only so CI can start the stack. They aren't real secrets.

### Protected `main` branch

A GitHub ruleset protects `main`:

- Changes can only reach `main` through a pull request. Direct pushes and force pushes are rejected.
- Both `Go unit tests` and `Docker integration tests` must pass before a pull request can be merged.

The day-to-day workflow:

```bash
git switch main && git pull                # start from the latest main
git switch -c my-change                    # one branch per change
# ...edit, then commit...
git push -u origin my-change
gh pr create --fill                        # CI starts on the pull request
gh pr checks                               # see check status (or: gh run watch)
# if CI fails: fix, commit, and push to the same branch; CI runs again
gh pr merge --squash --delete-branch       # once both checks are green
git switch main && git pull
```

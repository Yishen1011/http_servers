from contextlib import asynccontextmanager

import joblib
from fastapi import FastAPI
from typing import Annotated
from pydantic import BaseModel, Field, StringConstraints
from config import model_path

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs ONCE at startup, before the first request is accepted
    app.state.model = joblib.load(model_path())
    yield
    # Runs once at shutdown (nothing to clean up here)

app = FastAPI(title="Chirpy spam scorer", lifespan=lifespan)

class ScoreRequest(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=140)]

class ScoreResponse(BaseModel):
    spam: float = Field(ge=0, le=1)

@app.post("/score", response_model=ScoreResponse)
def score(req: ScoreRequest) -> ScoreResponse:
    # sync def: predict_proba is CPU-bound, so FastAPI runs it in a threadpool
    proba = app.state.model.predict_proba([req.text])[0][1]
    return ScoreResponse(spam=round(float(proba), 4))

@app.get("/healthz")
def healthz():
    return {"status": "ok"}

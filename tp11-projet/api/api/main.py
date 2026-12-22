import hashlib
import logging
import os
import secrets
import threading
import time
import uuid
from collections import defaultdict, deque
from pathlib import Path
from typing import Annotated

import joblib
import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Request, Security
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, ConfigDict, Field

VERSION_MODELE = "1.0.0"
API_KEY = os.getenv("API_KEY", "")
LIMIT_PER_MINUTE = int(os.getenv("LIMIT_PER_MINUTE", "60"))
ORIGINS = [
    origin.strip()
    for origin in os.getenv("ORIGINES_WEB", "").split(",")
    if origin.strip()
]
MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "model.pkl"
if not API_KEY:
    raise RuntimeError("API_KEY must be configured")
if LIMIT_PER_MINUTE < 1:
    raise RuntimeError("LIMIT_PER_MINUTE must be positive")

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("fraude-api")
logger.info("origines web autorisees (CORS) : %s", ORIGINS or "AUCUNE")
model = joblib.load(MODEL_PATH)
app = FastAPI(title="API de detection de fraude", version=VERSION_MODELE)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-API-Key"],
)

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
request_times = defaultdict(deque)
limiter_lock = threading.Lock()


class Transaction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    montant: float = Field(gt=0, le=1_000_000)
    anciennete: int = Field(ge=0, le=600)
    freq_24h: int = Field(ge=0, le=500)
    nuit: int = Field(ge=0, le=1)


class Prediction(BaseModel):
    fraude: bool
    probabilite: float
    version_modele: str
    id_requete: str


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    fields = [
        ".".join(str(part) for part in error["loc"][1:])
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={"detail": "Invalid request", "fields": fields},
    )


def verify_api_key(key: Annotated[str | None, Security(api_key_header)]) -> str:
    if not key or not secrets.compare_digest(key, API_KEY):
        raise HTTPException(status_code=401, detail="API key missing or invalid")
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def enforce_rate_limit(key_fingerprint: Annotated[str, Depends(verify_api_key)]) -> None:
    now = time.monotonic()
    with limiter_lock:
        window = request_times[key_fingerprint]
        while window and now - window[0] >= 60:
            window.popleft()
        if len(window) >= LIMIT_PER_MINUTE:
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded",
                headers={"Retry-After": "60"},
            )
        window.append(now)


@app.get("/health")
def health() -> dict[str, str | bool]:
    return {"statut": "ok", "modele_charge": model is not None}


@app.get("/v1/model-info", dependencies=[Depends(enforce_rate_limit)])
def model_info() -> dict[str, object]:
    return {
        "version_modele": VERSION_MODELE,
        "variables": list(model.feature_names_in_),
    }


@app.post(
    "/v1/predict",
    response_model=Prediction,
    dependencies=[Depends(enforce_rate_limit)],
)
def predict(transaction: Transaction) -> Prediction:
    started = time.perf_counter()
    features = pd.DataFrame([transaction.model_dump()])
    probability = float(model.predict_proba(features)[0, 1])
    request_id = uuid.uuid4().hex[:8]
    duration_ms = (time.perf_counter() - started) * 1000
    logger.info(
        "prediction id=%s version=%s proba=%.4f duration_ms=%.1f",
        request_id,
        VERSION_MODELE,
        probability,
        duration_ms,
    )
    return Prediction(
        fraude=probability > 0.5,
        probabilite=round(probability, 4),
        version_modele=VERSION_MODELE,
        id_requete=request_id,
    )

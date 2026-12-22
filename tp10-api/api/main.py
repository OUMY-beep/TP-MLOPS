import hashlib
import logging
import os
import re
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
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, ConfigDict, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

VERSION_MODELE = "1.0.0"
API_KEY = os.getenv("API_KEY", "")
LIMIT_PER_MINUTE = int(os.getenv("LIMIT_PER_MINUTE", "60"))
AUTH_FAILURES_PER_MINUTE = int(os.getenv("AUTH_FAILURES_PER_MINUTE", "10"))
MAX_BODY_BYTES = int(os.getenv("MAX_BODY_BYTES", "4096"))
REDIS_URL = os.getenv("REDIS_URL", "")
WORKERS = int(os.getenv("WEB_CONCURRENCY", "1"))
EXPOSE_DOCS = os.getenv("EXPOSE_DOCS", "0") == "1"
MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "model.pkl"
REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9-]{8,64}$")

if not API_KEY:
    raise RuntimeError("API_KEY must be configured")
if LIMIT_PER_MINUTE < 1 or AUTH_FAILURES_PER_MINUTE < 1:
    raise RuntimeError("Rate limits must be positive")
if WORKERS > 1 and not REDIS_URL:
    raise RuntimeError("REDIS_URL is required when WEB_CONCURRENCY > 1")

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("fraude-api")
model = joblib.load(MODEL_PATH)
app = FastAPI(
    title="API de detection de fraude",
    version=VERSION_MODELE,
    docs_url="/docs" if EXPOSE_DOCS else None,
    redoc_url="/redoc" if EXPOSE_DOCS else None,
    openapi_url="/openapi.json" if EXPOSE_DOCS else None,
)
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


class MemoryRateLimiter:
    """Fenetre glissante d'une minute, propre a un seul processus."""

    def __init__(self) -> None:
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def _window(self, bucket: str, now: float) -> deque:
        window = self._hits[bucket]
        while window and now - window[0] >= 60:
            window.popleft()
        if not window:
            self._hits.pop(bucket, None)
            window = self._hits[bucket]
        return window

    def is_blocked(self, bucket: str, limit: int) -> bool:
        with self._lock:
            return len(self._window(bucket, time.monotonic())) >= limit

    def hit(self, bucket: str, limit: int) -> bool:
        now = time.monotonic()
        with self._lock:
            window = self._window(bucket, now)
            if len(window) >= limit:
                return False
            window.append(now)
            return True

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


class RedisRateLimiter:
    """Fenetre fixe d'une minute, partagee entre workers et conteneurs."""

    def __init__(self, url: str) -> None:
        import redis

        self._redis = redis.Redis.from_url(url)

    @staticmethod
    def _key(bucket: str) -> str:
        return f"rl:{bucket}:{int(time.time() // 60)}"

    def is_blocked(self, bucket: str, limit: int) -> bool:
        value = self._redis.get(self._key(bucket))
        return value is not None and int(value) >= limit

    def hit(self, bucket: str, limit: int) -> bool:
        key = self._key(bucket)
        pipe = self._redis.pipeline()
        pipe.incr(key)
        pipe.expire(key, 61)
        count, _ = pipe.execute()
        return int(count) <= limit

    def reset(self) -> None:
        self._redis.flushdb()


limiter = RedisRateLimiter(REDIS_URL) if REDIS_URL else MemoryRateLimiter()


class Transaction(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    montant: float = Field(gt=0, le=1_000_000, allow_inf_nan=False)
    anciennete: int = Field(ge=0, le=600)
    freq_24h: int = Field(ge=0, le=500)
    nuit: int = Field(ge=0, le=1)


class Prediction(BaseModel):
    fraude: bool
    probabilite: float
    version_modele: str
    id_requete: str


def error_response(request: Request, status_code: int, detail: str, **extra) -> JSONResponse:
    request_id = getattr(request.state, "request_id", "")
    return JSONResponse(
        status_code=status_code,
        content={"detail": detail, "id_requete": request_id, **extra},
        headers={"X-Request-ID": request_id},
    )


@app.middleware("http")
async def request_context(request: Request, call_next):
    supplied = request.headers.get("X-Request-ID", "")
    request_id = supplied if REQUEST_ID_PATTERN.match(supplied) else uuid.uuid4().hex
    request.state.request_id = request_id
    started = time.perf_counter()

    content_length = request.headers.get("content-length")
    if content_length and (not content_length.isdigit() or int(content_length) > MAX_BODY_BYTES):
        response = error_response(request, 413, "Request too large")
    else:
        try:
            response = await call_next(request)
        except Exception:
            logger.exception("unhandled_error id=%s path=%s", request_id, request.url.path)
            response = error_response(request, 500, "Internal error")

    response.headers["X-Request-ID"] = request_id
    logger.info(
        "request id=%s method=%s path=%s status=%s duration_ms=%.1f",
        request_id,
        request.method,
        request.url.path,
        response.status_code,
        (time.perf_counter() - started) * 1000,
    )
    return response


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    fields = sorted(
        {".".join(str(part) for part in error["loc"][1:]) for error in exc.errors()}
    )
    return error_response(request, 422, "Invalid request", fields=fields)


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    response = error_response(request, exc.status_code, str(exc.detail))
    for name, value in (exc.headers or {}).items():
        response.headers[name] = value
    return response


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def verify_api_key(
    request: Request, key: Annotated[str | None, Security(api_key_header)]
) -> str:
    failure_bucket = f"authfail:{client_ip(request)}"
    if limiter.is_blocked(failure_bucket, AUTH_FAILURES_PER_MINUTE):
        raise HTTPException(
            status_code=429, detail="Rate limit exceeded", headers={"Retry-After": "60"}
        )
    if not key or not secrets.compare_digest(key.encode("utf-8"), API_KEY.encode("utf-8")):
        limiter.hit(failure_bucket, AUTH_FAILURES_PER_MINUTE)
        logger.warning("auth_failed id=%s", request.state.request_id)
        raise HTTPException(status_code=401, detail="API key missing or invalid")
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def enforce_rate_limit(key_fingerprint: Annotated[str, Depends(verify_api_key)]) -> None:
    if not limiter.hit(f"key:{key_fingerprint}", LIMIT_PER_MINUTE):
        raise HTTPException(
            status_code=429, detail="Rate limit exceeded", headers={"Retry-After": "60"}
        )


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
def predict(transaction: Transaction, request: Request) -> Prediction:
    features = pd.DataFrame([transaction.model_dump()])
    probability = float(model.predict_proba(features)[0, 1])
    request_id = request.state.request_id
    logger.info(
        "prediction id=%s version=%s proba=%.4f",
        request_id,
        VERSION_MODELE,
        probability,
    )
    return Prediction(
        fraude=probability > 0.5,
        probabilite=round(probability, 4),
        version_modele=VERSION_MODELE,
        id_requete=request_id,
    )

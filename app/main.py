from __future__ import annotations

import time
import uuid
from collections import defaultdict, deque
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.endpoints import error, router
from app.config import ROOT, get_settings
from app.models.model_manager import get_model_manager

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    get_model_manager().start()  # production: raises and stops start-up if the model is missing
    yield


app = FastAPI(
    title="UrduStack",
    description="Safety checks for Roman Urdu, Urdu script and English messages.",
    version="0.2.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.show_docs else None,
    redoc_url=None,
    openapi_url="/openapi.json" if settings.show_docs else None,
)

if settings.cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "Idempotency-Key"],
    )

_CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; "
    "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'"
)
_hits: dict[str, deque] = defaultdict(deque)


@app.middleware("http")
async def guard(request: Request, call_next):
    request.state.request_id = uuid.uuid4().hex
    # Simple per-IP limit for /v1 (X1). Replaced by per-key limits in Phase 5.
    if request.url.path.startswith("/v1/"):
        ip = request.client.host if request.client else "unknown"
        now, q = time.monotonic(), _hits[ip]
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= settings.rate_limit_per_minute:
            resp = error(429, "rate_limited", "Too many requests. Wait a minute and try again.", request)
            resp.headers["Retry-After"] = "60"
            return resp
        q.append(now)
    try:
        response = await call_next(request)
    except Exception:  # never send raw error text to users (C8)
        response = error(500, "internal_error", "Something went wrong on our side. This is not a result.", request)
    response.headers["X-Request-ID"] = request.state.request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if not request.url.path.startswith("/docs"):
        response.headers["Content-Security-Policy"] = _CSP
    if settings.production:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    first = exc.errors()[0] if exc.errors() else {}
    loc = [str(x) for x in first.get("loc", []) if x != "body"]
    return error(422, "invalid_request", first.get("msg", "Invalid request."), request, ".".join(loc) or None)


app.include_router(router)

static_dir = ROOT / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

    @app.get("/", include_in_schema=False)
    def root():
        return FileResponse(static_dir / "index.html")

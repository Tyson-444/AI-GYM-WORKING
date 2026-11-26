"""FastAPI entrypoint.

Run locally:
    uvicorn app.main:app --reload --port 8000
"""

from __future__ import annotations

import logging
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Deque, Dict

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import get_settings
from .routers.api import router as api_router
from .schemas import HealthResponse

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("ai_gym_trainer")

settings = get_settings()

app = FastAPI(
    title="AI Beginner Gym Trainer API",
    version="1.0.0",
    description="Stateless backend that turns a short intake form into a personalised 7-day beginner plan.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins or ["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

_hits: Dict[str, Deque[float]] = defaultdict(deque)


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    """Sliding-window limiter per IP (PRD §8: 10 req/min to protect the LLM budget)."""
    path = request.url.path
    if not path.startswith("/api/") or settings.rate_limit_requests <= 0:
        return await call_next(request)

    client_ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    window = settings.rate_limit_window_seconds
    bucket = _hits[client_ip]

    while bucket and now - bucket[0] > window:
        bucket.popleft()

    if len(bucket) >= settings.rate_limit_requests:
        retry_after = max(1, int(window - (now - bucket[0])))
        return JSONResponse(
            status_code=429,
            content={"detail": "Too many requests. Please wait a minute and try again."},
            headers={"Retry-After": str(retry_after)},
        )

    bucket.append(now)
    return await call_next(request)


@app.get("/health", response_model=HealthResponse, tags=["meta"])
async def health() -> HealthResponse:
    return HealthResponse(
        llm_enabled=settings.llm_enabled,
        provider=settings.llm_provider,
        fallback_forced=settings.use_fallback_plans,
    )


app.include_router(api_router, prefix="/api/v1")

# Optional single-container deploy: serve the built React app when it exists,
# otherwise expose a tiny JSON landing document at the root.
_frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _frontend_dist.is_dir():
    app.mount("/", StaticFiles(directory=str(_frontend_dist), html=True), name="frontend")
    logger.info("serving built frontend from %s", _frontend_dist)
else:

    @app.get("/", include_in_schema=False)
    async def root() -> dict:
        return {
            "service": "ai-gym-trainer",
            "docs": "/docs",
            "api": "/api/v1",
            "frontend": "not built (run `npm run build` in frontend/)",
        }

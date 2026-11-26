"""Runtime configuration loaded from environment variables (see .env.example)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache

try:  # python-dotenv is optional at runtime
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover - dotenv ships in requirements.txt
    pass


def _bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return float(raw)
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    """Everything the backend needs to talk to an LLM, with safe defaults."""

    # "gemini" | "openai" | "none"
    llm_provider: str = field(default_factory=lambda: os.getenv("LLM_PROVIDER", "gemini").strip().lower())
    llm_model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "").strip())
    llm_base_url: str = field(default_factory=lambda: os.getenv("LLM_BASE_URL", "").strip().rstrip("/"))
    llm_api_key: str = field(default_factory=lambda: os.getenv("LLM_API_KEY", "").strip())

    # PRD §8 rollback switch: serve curated plans instead of calling the LLM.
    use_fallback_plans: bool = field(default_factory=lambda: _bool("USE_FALLBACK_PLANS", False))
    request_timeout_seconds: float = field(default_factory=lambda: _float("LLM_TIMEOUT_SECONDS", 25.0))
    generation_retries: int = field(default_factory=lambda: _int("LLM_GENERATION_RETRIES", 1))

    # Rate limiting (PRD §8: 10 requests/minute per IP).
    rate_limit_requests: int = field(default_factory=lambda: _int("RATE_LIMIT_REQUESTS", 10))
    rate_limit_window_seconds: int = field(default_factory=lambda: _int("RATE_LIMIT_WINDOW_SECONDS", 60))

    allowed_origins: str = field(
        default_factory=lambda: os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    )

    # Gemini model slug is part of the URL, so give it a sane default.
    @property
    def effective_model(self) -> str:
        if self.llm_model:
            return self.llm_model
        return "gemini-2.0-flash" if self.llm_provider == "gemini" else "gpt-4o-mini"

    @property
    def llm_enabled(self) -> bool:
        """True only when we have credentials and fallback has not been forced."""
        if self.use_fallback_plans or self.llm_provider in {"", "none"}:
            return False
        return bool(self.llm_api_key)

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

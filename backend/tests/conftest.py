"""Test harness defaults: no LLM key, no rate limiting, deterministic fallbacks."""

from __future__ import annotations

import os

os.environ.setdefault("USE_FALLBACK_PLANS", "true")
os.environ.setdefault("LLM_API_KEY", "")
os.environ.setdefault("RATE_LIMIT_REQUESTS", "0")

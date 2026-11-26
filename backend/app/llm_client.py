"""Provider-agnostic LLM access (PRD §6: dependencies must be replaceable).

Both clients implement the same tiny interface, so swapping Gemini for an
OpenAI-compatible endpoint (including a self-hosted Ollama or vLLM server) is a
configuration change, never a code change in the routers.
"""

from __future__ import annotations

from typing import List, Optional, Protocol

import httpx

from .config import Settings, get_settings


class LLMError(RuntimeError):
    """Raised when the provider is unreachable, slow, or returns junk."""


class LLMClient(Protocol):
    async def generate_json(self, system: str, user: str) -> str: ...

    async def generate_text(self, system: str, messages: List[dict]) -> str: ...


class GeminiClient:
    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(self, api_key: str, model: str, timeout: float = 25.0) -> None:
        self._api_key = api_key
        self._model = model
        self._timeout = timeout

    async def _post(self, body: dict) -> str:
        url = f"{self.BASE_URL}/{self._model}:generateContent"
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(url, params={"key": self._api_key}, json=body)
        except httpx.HTTPError as exc:  # network, timeout, DNS
            raise LLMError(f"gemini request failed: {exc}") from exc

        if response.status_code >= 400:
            raise LLMError(f"gemini returned {response.status_code}: {response.text[:300]}")

        try:
            payload = response.json()
            parts = payload["candidates"][0]["content"]["parts"]
        except (KeyError, IndexError, ValueError) as exc:
            raise LLMError(f"unexpected gemini response shape: {response.text[:300]}") from exc

        text = "".join(part.get("text", "") for part in parts).strip()
        if not text:
            raise LLMError("gemini returned an empty completion")
        return text

    async def generate_json(self, system: str, user: str) -> str:
        return await self._post(
            {
                "systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": user}]}],
                "generationConfig": {
                    "responseMimeType": "application/json",
                    "temperature": 0.4,
                    "maxOutputTokens": 4096,
                },
            }
        )

    async def generate_text(self, system: str, messages: List[dict]) -> str:
        contents = []
        for message in messages:
            if message["role"] == "system":
                continue
            role = "model" if message["role"] == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": message["content"]}]})
        return await self._post(
            {
                "systemInstruction": {"parts": [{"text": system}]},
                "contents": contents,
                "generationConfig": {"temperature": 0.6, "maxOutputTokens": 512},
            }
        )


class OpenAICompatibleClient:
    """Works with OpenAI, Azure-style gateways, Together, Groq, Ollama, vLLM..."""

    def __init__(self, api_key: str, model: str, base_url: str = "", timeout: float = 25.0) -> None:
        self._api_key = api_key
        self._model = model
        self._base_url = (base_url or "https://api.openai.com/v1").rstrip("/")
        self._timeout = timeout

    async def _post(self, body: dict) -> str:
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    f"{self._base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self._api_key}"},
                    json={**body, "model": self._model},
                )
        except httpx.HTTPError as exc:
            raise LLMError(f"llm request failed: {exc}") from exc

        if response.status_code >= 400:
            raise LLMError(f"llm returned {response.status_code}: {response.text[:300]}")

        try:
            payload = response.json()
            return payload["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError, ValueError) as exc:
            raise LLMError(f"unexpected llm response shape: {response.text[:300]}") from exc

    async def generate_json(self, system: str, user: str) -> str:
        return await self._post(
            {
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "response_format": {"type": "json_object"},
                "temperature": 0.4,
                "max_tokens": 4096,
            }
        )

    async def generate_text(self, system: str, messages: List[dict]) -> str:
        payload_messages = [{"role": "system", "content": system}, *messages]
        return await self._post(
            {"messages": payload_messages, "temperature": 0.6, "max_tokens": 512}
        )


def get_llm_client(settings: Optional[Settings] = None) -> Optional[LLMClient]:
    """Return a configured client, or None when we should use fallbacks."""
    settings = settings or get_settings()
    if not settings.llm_enabled:
        return None

    if settings.llm_provider == "gemini":
        return GeminiClient(settings.llm_api_key, settings.effective_model, settings.request_timeout_seconds)
    if settings.llm_provider in {"openai", "openai-compatible", "ollama", "vllm"}:
        return OpenAICompatibleClient(
            settings.llm_api_key,
            settings.effective_model,
            settings.llm_base_url,
            settings.request_timeout_seconds,
        )
    return None

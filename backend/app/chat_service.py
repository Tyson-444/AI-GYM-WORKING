"""Chat orchestration with a graceful offline path."""

from __future__ import annotations

import logging
from typing import Optional

from . import fallback_chat, prompts
from .config import Settings, get_settings
from .llm_client import LLMClient, LLMError, get_llm_client
from .schemas import ChatRequest, ChatResponse

logger = logging.getLogger(__name__)


async def answer_chat(
    request: ChatRequest,
    client: Optional[LLMClient] = None,
    settings: Optional[Settings] = None,
) -> ChatResponse:
    settings = settings or get_settings()
    client = client if client is not None else get_llm_client(settings)

    context = {key: str(value)[:200] for key, value in request.user_context.items()}

    if client is not None:
        messages = prompts.build_chat_messages(request.message, context, request.history)
        try:
            reply = await client.generate_text(prompts.CHAT_SYSTEM_PROMPT, messages)
            if reply.strip():
                return ChatResponse(reply=reply.strip(), source="llm")
        except LLMError as exc:
            logger.warning("chat LLM call failed, using canned answer: %s", exc)

    return ChatResponse(reply=fallback_chat.answer(request.message, context), source="fallback")

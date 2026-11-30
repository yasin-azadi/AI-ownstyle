"""Provider 1: any OpenAI-compatible chat completions API (OpenAI, OpenRouter, Groq, Ollama...)."""
import logging

import httpx

from app.core.config import Settings
from app.core.exceptions import LLMConfigError, LLMError
from app.llm.base import BaseLLMProvider, Message

logger = logging.getLogger("ownstyle.llm.api")


class ApiProvider(BaseLLMProvider):
    name = "api"

    def __init__(
        self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None
    ) -> None:
        if not settings.llm_api_key:
            raise LLMConfigError("LLM_API_KEY is not set (required when LLM_PROVIDER=api).")
        self._settings = settings
        self._transport = transport  # injectable for tests

    async def complete(self, messages: list[Message]) -> str:
        s = self._settings
        payload: dict = {
            "model": s.llm_api_model,
            "messages": messages,
            "temperature": s.llm_temperature,
        }
        if s.llm_api_json_mode:
            payload["response_format"] = {"type": "json_object"}

        url = f"{s.llm_api_base_url.rstrip('/')}/chat/completions"
        headers = {"Authorization": f"Bearer {s.llm_api_key}"}

        try:
            async with httpx.AsyncClient(timeout=s.llm_timeout, transport=self._transport) as client:
                response = await client.post(url, json=payload, headers=headers)
        except httpx.HTTPError as exc:
            raise LLMError(f"Could not reach the LLM API: {exc.__class__.__name__}") from exc

        if response.status_code >= 400:
            # The upstream body may contain details we do not want to expose; log it only.
            logger.error("LLM API error %s: %s", response.status_code, response.text[:500])
            raise LLMError(f"The LLM API returned HTTP {response.status_code}.")

        try:
            return response.json()["choices"][0]["message"]["content"] or ""
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise LLMError("Unexpected response format from the LLM API.") from exc

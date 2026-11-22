"""Provider-agnostic LLM client. Configure via environment variables."""
import logging
from typing import Optional

import httpx

from config import settings

log = logging.getLogger("clausewise.llm")


class LLMError(Exception):
    def __init__(self, code: str, message: str, status: int = 502):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


class LLMClient:
    async def complete(self, system: str, user: str, max_tokens: int = 4096) -> str:
        if not settings.llm_configured:
            raise LLMError(
                "llm_not_configured",
                "No AI provider is configured. Copy backend/.env.example to backend/.env, "
                "set LLM_API_KEY (and LLM_PROVIDER / LLM_MODEL if needed), then restart the backend.",
                503,
            )
        provider = settings.llm_provider
        try:
            async with httpx.AsyncClient(timeout=settings.llm_timeout) as client:
                if provider == "anthropic":
                    base = settings.llm_base_url or "https://api.anthropic.com"
                    r = await client.post(
                        f"{base}/v1/messages",
                        headers={"x-api-key": settings.llm_api_key, "anthropic-version": "2023-06-01"},
                        json={"model": settings.llm_model, "max_tokens": max_tokens, "system": system,
                              "messages": [{"role": "user", "content": user}]},
                    )
                elif provider == "openai":
                    base = settings.llm_base_url or "https://api.openai.com/v1"
                    r = await client.post(
                        f"{base}/chat/completions",
                        headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                        json={"model": settings.llm_model, "max_tokens": max_tokens,
                              "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]},
                    )
                else:
                    raise LLMError("llm_bad_config", f"Unknown LLM_PROVIDER '{provider}'. Use 'anthropic' or 'openai'.", 500)
        except httpx.TimeoutException:
            raise LLMError("llm_timeout", "The AI provider took too long to respond. Please try again.", 504)
        except httpx.HTTPError:
            raise LLMError("llm_unreachable", "Could not reach the AI provider. Check your network and LLM_BASE_URL.", 502)

        if r.status_code in (401, 403):
            raise LLMError("llm_auth", "The AI provider rejected the server's credentials. Check LLM_API_KEY.", 502)
        if r.status_code == 429:
            raise LLMError("llm_rate_limited", "The AI provider is rate-limiting requests. Wait a moment and try again.", 429)
        if r.status_code >= 400:
            log.warning("LLM HTTP %s", r.status_code)  # status only; never log bodies (may echo document text)
            raise LLMError("llm_error", "The AI provider returned an error. Please try again.", 502)
        try:
            body = r.json()
            if provider == "anthropic":
                return "".join(b.get("text", "") for b in body["content"] if b.get("type") == "text")
            return body["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, ValueError):
            raise LLMError("llm_bad_response", "The AI provider returned an unexpected response.", 502)

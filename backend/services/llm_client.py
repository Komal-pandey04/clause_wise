"""Provider-agnostic LLM client. Configure via backend/.env."""
import logging
from typing import Any, Tuple

import httpx

from config import settings

log = logging.getLogger("clausewise.llm")

_BLOCKED_FINISH_REASONS = {"SAFETY", "RECITATION", "BLOCKLIST", "PROHIBITED_CONTENT", "SPII"}


class LLMError(Exception):
    def __init__(self, code: str, message: str, status: int = 502):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def _parse_error_info(r: httpx.Response) -> Tuple[str, str, list[str]]:
    """Safely extract provider status, message, and error reasons without echoing user text."""
    try:
        data: Any = r.json()
    except ValueError:
        return "", "", []
    if not isinstance(data, dict):
        return "", "", []
    err = data.get("error")
    if isinstance(err, dict):
        status = str(err.get("status", "")).strip()
        msg = str(err.get("message", "")).strip()
        details = err.get("details") or []
        reasons = [str(d.get("reason", "")) for d in details if isinstance(d, dict) and d.get("reason")]
        return status, msg[:300], reasons
    return "", str(data.get("message", ""))[:300], []


def _is_invalid_key_error(status_code: int, provider_status: str, err_msg: str, reasons: list[str]) -> bool:
    if status_code in (401, 403):
        return True
    if "API_KEY_INVALID" in reasons or provider_status in ("UNAUTHENTICATED", "PERMISSION_DENIED"):
        return True
    lowered = err_msg.lower()
    return "api key not valid" in lowered or "invalid api key" in lowered or "api_key_invalid" in lowered


def _raise_http_error(r: httpx.Response, provider: str) -> None:
    provider_status, err_msg, reasons = _parse_error_info(r)
    if _is_invalid_key_error(r.status_code, provider_status, err_msg, reasons):
        log.warning("LLM authentication failed (provider=%s, http=%s, status=%s): %s",
                    provider, r.status_code, provider_status or "-", err_msg or "credentials rejected")
        raise LLMError(
            "llm_auth",
            "The AI provider rejected the API key. Check GEMINI_API_KEY in backend/.env.",
            502,
        )
    if r.status_code == 404 or provider_status == "NOT_FOUND":
        log.error("LLM model not found (provider=%s, model=%s, http=%s): %s",
                  provider, settings.llm_model, r.status_code, err_msg or "not found")
        raise LLMError(
            "llm_model_not_found",
            f"The configured AI model '{settings.llm_model}' is unavailable or not found. Check LLM_MODEL in backend/.env.",
            502,
        )
    if r.status_code == 429 or provider_status == "RESOURCE_EXHAUSTED":
        log.warning("LLM rate/quota limit exceeded (provider=%s, model=%s, http=%s): %s",
                    provider, settings.llm_model, r.status_code, err_msg or "rate limited")
        raise LLMError(
            "llm_rate_limited",
            "The AI provider quota or rate limit was exceeded. Wait a moment or check your API quota, then try again.",
            429,
        )
    if r.status_code == 503 or provider_status == "UNAVAILABLE":
        log.warning("LLM service unavailable (provider=%s, model=%s, http=%s): %s",
                    provider, settings.llm_model, r.status_code, err_msg or "unavailable")
        raise LLMError(
            "llm_unavailable",
            "The AI model is temporarily overloaded or unavailable. Please try again in a moment.",
            503,
        )
    if r.status_code == 400:
        log.error("LLM bad request (provider=%s, model=%s, status=%s): %s",
                  provider, settings.llm_model, provider_status or "-", err_msg or "bad request")
        raise LLMError(
            "llm_bad_request",
            "The AI provider rejected the request configuration. Check backend logs and model settings.",
            502,
        )
    log.error("LLM HTTP %s (provider=%s, model=%s, status=%s): %s",
              r.status_code, provider, settings.llm_model, provider_status or "-", err_msg or "upstream error")
    raise LLMError("llm_error", f"The AI provider returned HTTP {r.status_code}. Check backend logs and try again.", 502)


class LLMClient:
    async def complete(self, system: str, user: str, max_tokens: int = 4096) -> str:
        provider = settings.llm_provider
        if not settings.llm_configured:
            log.warning("LLM request blocked: missing API key for provider=%s", provider)
            raise LLMError(
                "llm_not_configured",
                "No AI provider is configured. Copy backend/.env.example to backend/.env, "
                "set GEMINI_API_KEY, then restart the backend.",
                503,
            )

        try:
            async with httpx.AsyncClient(timeout=settings.llm_timeout) as client:
                if provider == "gemini":
                    base = settings.llm_base_url or "https://generativelanguage.googleapis.com/v1beta"
                    r = await client.post(
                        f"{base}/models/{settings.llm_model}:generateContent",
                        headers={"x-goog-api-key": settings.llm_api_key, "Content-Type": "application/json"},
                        json={
                            "system_instruction": {"parts": [{"text": system}]},
                            "contents": [{"role": "user", "parts": [{"text": user}]}],
                            "generationConfig": {
                                "maxOutputTokens": max(max_tokens, 2048),
                                "responseMimeType": "application/json",
                            },
                        },
                    )
                elif provider == "anthropic":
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
                    log.error("Invalid LLM_PROVIDER configuration: %r", provider)
                    raise LLMError("llm_bad_config", f"Unknown LLM_PROVIDER '{provider}'. Use 'gemini', 'anthropic', or 'openai'.", 500)
        except httpx.TimeoutException as e:
            log.warning("LLM request timed out (provider=%s, model=%s, exc=%s)", provider, settings.llm_model, type(e).__name__)
            raise LLMError("llm_timeout", "The AI provider took too long to respond. Please try again.", 504)
        except httpx.HTTPError as e:
            log.error("LLM network error (provider=%s, model=%s, exc=%s): %s", provider, settings.llm_model, type(e).__name__, e)
            raise LLMError("llm_unreachable", "Could not reach the AI provider. Check your internet connection and LLM_BASE_URL.", 502)

        if r.status_code >= 400:
            _raise_http_error(r, provider)

        try:
            body = r.json()
        except ValueError as e:
            log.error("LLM response was not valid JSON (provider=%s, exc=%s)", provider, type(e).__name__)
            raise LLMError("llm_bad_response", "The AI provider returned a malformed non-JSON response. Please try again.", 502)

        if provider == "gemini":
            block_reason = (body.get("promptFeedback") or {}).get("blockReason")
            if block_reason:
                log.warning("Gemini blocked prompt (reason=%s)", block_reason)
                raise LLMError("llm_blocked", "The AI provider could not process this document due to safety filters.", 502)
            try:
                candidate = body["candidates"][0]
                finish_reason = candidate.get("finishReason")
                if finish_reason in _BLOCKED_FINISH_REASONS:
                    log.warning("Gemini candidate blocked (finishReason=%s)", finish_reason)
                    raise LLMError("llm_blocked", "The AI provider could not complete this request due to safety filters.", 502)
                parts = candidate["content"]["parts"]
                text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
            except (KeyError, IndexError, TypeError) as e:
                log.error("Unexpected Gemini response structure (exc=%s, keys=%s)", type(e).__name__, list(body.keys()) if isinstance(body, dict) else type(body).__name__)
                raise LLMError("llm_bad_response", "The AI provider returned an unexpected response structure. Please try again.", 502)
            if not text.strip():
                log.warning("Gemini returned empty text (finishReason=%s)", finish_reason)
                raise LLMError("llm_bad_response", "The AI provider returned an empty response. Please try again.", 502)
            return text

        try:
            if provider == "anthropic":
                text = "".join(b.get("text", "") for b in body["content"] if b.get("type") == "text")
            else:
                text = body["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError) as e:
            log.error("Unexpected %s response structure (exc=%s)", provider, type(e).__name__)
            raise LLMError("llm_bad_response", "The AI provider returned an unexpected response structure. Please try again.", 502)
        if not text.strip():
            log.warning("%s returned empty text", provider)
            raise LLMError("llm_bad_response", "The AI provider returned an empty response. Please try again.", 502)
        return text

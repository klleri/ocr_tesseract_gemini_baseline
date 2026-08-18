"""Google Gen AI SDK adapter using structured JSON output."""

from __future__ import annotations

import os

from document_intelligence.config import LLMConfig
from document_intelligence.llm.base import LLMRequest, LLMResponse, ProviderError


class GeminiProvider:
    def __init__(self, config: LLMConfig) -> None:
        self.config = config

    @property
    def name(self) -> str:
        return "gemini"

    @property
    def model(self) -> str:
        return self.config.model

    def generate(self, request: LLMRequest) -> LLMResponse:
        api_key = os.getenv(self.config.api_key_env)
        if not api_key:
            raise ProviderError(
                f"Missing API key in environment variable {self.config.api_key_env}"
            )
        try:
            from google import genai
            from google.genai import types
        except ImportError as exc:  # pragma: no cover - optional provider
            raise ProviderError("Install the 'gemini' extra to use Gemini") from exc
        client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=int(self.config.timeout_seconds * 1000)),
        )
        try:
            response = client.models.generate_content(
                model=self.model,
                contents=request.user_content,
                config=types.GenerateContentConfig(
                    system_instruction=request.system_instruction,
                    temperature=0,
                    response_mime_type="application/json",
                    response_json_schema=request.response_schema,
                ),
            )
        except Exception as exc:  # provider SDK has several transport error types
            status = getattr(exc, "code", None) or getattr(exc, "status_code", None)
            retryable = status in {408, 429, 500, 502, 503, 504}
            raise ProviderError(
                f"Gemini request failed (status={status})", retryable=retryable
            ) from exc
        finally:
            client.close()
        usage = getattr(response, "usage_metadata", None)
        finish = None
        candidates = getattr(response, "candidates", None) or []
        if candidates:
            finish = str(getattr(candidates[0], "finish_reason", ""))
        text = response.text or ""
        if not text or "MAX_TOKENS" in (finish or ""):
            raise ProviderError("Gemini returned empty or truncated structured output")
        return LLMResponse(
            text=text,
            provider=self.name,
            model=self.model,
            input_tokens=int(getattr(usage, "prompt_token_count", 0) or 0),
            output_tokens=int(getattr(usage, "candidates_token_count", 0) or 0),
            finish_reason=finish,
        )

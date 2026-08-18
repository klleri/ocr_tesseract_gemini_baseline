"""Optional Ollama-compatible local provider using only the standard library."""

from __future__ import annotations

import json
import urllib.error
import urllib.request

from document_intelligence.config import LLMConfig
from document_intelligence.llm.base import LLMRequest, LLMResponse, ProviderError


class LocalProvider:
    def __init__(self, config: LLMConfig) -> None:
        self.config = config

    @property
    def name(self) -> str:
        return "local"

    @property
    def model(self) -> str:
        return self.config.model

    def generate(self, request: LLMRequest) -> LLMResponse:
        payload = json.dumps(
            {
                "model": self.model,
                "system": request.system_instruction,
                "prompt": request.user_content,
                "format": request.response_schema,
                "stream": False,
                "options": {"temperature": 0},
            }
        ).encode()
        http_request = urllib.request.Request(
            self.config.local_url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(
                http_request, timeout=self.config.timeout_seconds
            ) as response:
                body = json.loads(response.read())
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise ProviderError("Local provider request failed", retryable=True) from exc
        text = str(body.get("response", ""))
        if not text or body.get("done") is False:
            raise ProviderError("Local provider returned empty or truncated output")
        return LLMResponse(text=text, provider=self.name, model=self.model)

"""Structured JSON operation logs that deliberately exclude document content."""

from __future__ import annotations

import json
import logging
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, ClassVar


class OperationLogger:
    ALLOWED_FIELDS: ClassVar[set[str]] = {
        "trace_id",
        "document_id",
        "page_id",
        "stage",
        "provider",
        "model",
        "reason",
        "attempt",
        "duration_ms",
        "input_tokens",
        "output_tokens",
        "estimated_cost",
        "http_code",
        "fallback",
        "cache",
        "error_category",
        "status",
    }

    def __init__(self, path: Path | None = None, level: str = "INFO") -> None:
        self.path = path
        self.level = getattr(logging, level.upper(), logging.INFO)

    def emit(self, **event: Any) -> None:
        safe = {key: value for key, value in event.items() if key in self.ALLOWED_FIELDS}
        safe.setdefault("trace_id", uuid.uuid4().hex)
        safe["timestamp"] = time.time()
        line = json.dumps(safe, ensure_ascii=False, default=str, sort_keys=True)
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as stream:
                stream.write(line + "\n")
        if self.level <= logging.INFO:
            logging.getLogger("document_intelligence").info(line)

    @contextmanager
    def span(self, stage: str, **event: Any) -> Iterator[None]:
        started = time.perf_counter()
        try:
            yield
        except Exception as exc:
            self.emit(
                stage=stage,
                duration_ms=round((time.perf_counter() - started) * 1000, 3),
                status="error",
                error_category=type(exc).__name__,
                **event,
            )
            raise
        else:
            self.emit(
                stage=stage,
                duration_ms=round((time.perf_counter() - started) * 1000, 3),
                status="ok",
                **event,
            )

"""OCR provider contracts."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from document_intelligence.models import OCRWord


@dataclass(frozen=True)
class OCRProviderResult:
    text: str
    words: tuple[OCRWord, ...]
    mean_confidence: float


class OCREngine(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def version(self) -> str: ...

    def recognize(self, image: Any) -> OCRProviderResult: ...

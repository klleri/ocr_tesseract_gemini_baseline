"""Versioned, domain-neutral contracts shared by all pipeline stages."""

from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class FrozenModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class BoundingBox(FrozenModel):
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    width: int = Field(ge=0)
    height: int = Field(ge=0)


class Provenance(FrozenModel):
    document_id: str
    page_number: int = Field(ge=1)
    source: Literal["native_text", "ocr", "multimodal"]
    engine: str
    engine_version: str
    config_hash: str
    confidence: float | None = Field(default=None, ge=0, le=1)
    bounding_box: BoundingBox | None = None


class OCRWord(FrozenModel):
    text: str
    confidence: float = Field(ge=0, le=1)
    bounding_box: BoundingBox


class OCRQuality(FrozenModel):
    character_count: int = Field(ge=0)
    mean_confidence: float = Field(ge=0, le=1)
    invalid_character_ratio: float = Field(ge=0, le=1)
    empty: bool
    passed: bool
    reasons: tuple[str, ...] = ()


class OCRPage(FrozenModel):
    page_number: int = Field(ge=1)
    text: str
    words: tuple[OCRWord, ...] = ()
    provenance: tuple[Provenance, ...]
    quality: OCRQuality
    cache_hit: bool = False


class OCRDocument(FrozenModel):
    format_version: Literal["1.0"] = "1.0"
    document_id: str
    sha256: str
    mime_type: str
    pages: tuple[OCRPage, ...]

    @property
    def marked_text(self) -> str:
        return "\n\n".join(f"--- PAGE {page.page_number} ---\n{page.text}" for page in self.pages)


class Evidence(FrozenModel):
    page_number: int = Field(ge=1)
    quote: str = Field(min_length=1, max_length=1000)
    start: int | None = Field(default=None, ge=0)
    end: int | None = Field(default=None, ge=0)


class FieldStatus(StrEnum):
    CONFIRMED = "confirmed"
    INFERRED = "inferred"
    CONFLICTING = "conflicting"
    MISSING = "missing"
    REVIEW_REQUIRED = "review_required"


class ExtractedField(FrozenModel):
    value: Any = None
    status: FieldStatus
    confidence: float = Field(ge=0, le=1)
    evidence: tuple[Evidence, ...] = ()
    validation_messages: tuple[str, ...] = ()


class ExtractionResult(FrozenModel):
    format_version: Literal["1.0"] = "1.0"
    document_id: str
    profile: str
    schema_version: str
    prompt_version: str
    provider: str
    model: str
    fields: dict[str, ExtractedField]
    raw_response_sha256: tuple[str, ...] = ()
    requires_human_review: bool = False


class Chunk(FrozenModel):
    chunk_id: str
    text: str
    document_id: str
    page_number: int | None = None
    title: str | None = None
    section: str | None = None
    version: str = "1"
    metadata: dict[str, str] = Field(default_factory=dict)


class RetrievedChunk(FrozenModel):
    chunk: Chunk
    score: float
    lexical_score: float = 0
    semantic_score: float = 0
    rerank_score: float = 0


class RetrievalResult(FrozenModel):
    query: str
    strategy: str
    chunks: tuple[RetrievedChunk, ...]
    no_evidence: bool


__all__ = [
    "BoundingBox",
    "Chunk",
    "Evidence",
    "ExtractedField",
    "ExtractionResult",
    "FieldStatus",
    "OCRDocument",
    "OCRPage",
    "OCRQuality",
    "OCRWord",
    "Provenance",
    "RetrievalResult",
    "RetrievedChunk",
]

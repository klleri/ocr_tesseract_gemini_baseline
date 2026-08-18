"""Page-oriented OCR orchestration with quality gates, cache and checkpoint."""

from __future__ import annotations

import unicodedata
from pathlib import Path
from typing import Literal

from document_intelligence.config import AppConfig
from document_intelligence.ingestion import iter_document_pages, validate_document
from document_intelligence.models import OCRDocument, OCRPage, OCRQuality, Provenance
from document_intelligence.ocr.base import OCREngine, OCRProviderResult
from document_intelligence.ocr.cache import JsonFileCache, cache_key


def _quality(text: str, confidence: float, config: AppConfig) -> OCRQuality:
    invalid = sum(
        bool(char != "\n" and unicodedata.category(char).startswith("C")) for char in text
    )
    ratio = invalid / max(len(text), 1)
    reasons: list[str] = []
    if len(text.strip()) < config.ocr.min_chars:
        reasons.append("insufficient_characters")
    if confidence < config.ocr.min_confidence:
        reasons.append("low_confidence")
    if ratio > config.ocr.max_invalid_ratio:
        reasons.append("invalid_character_ratio")
    return OCRQuality(
        character_count=len(text),
        mean_confidence=confidence,
        invalid_character_ratio=ratio,
        empty=not text.strip(),
        passed=not reasons,
        reasons=tuple(reasons),
    )


class OCRPipeline:
    def __init__(self, config: AppConfig, engine: OCREngine) -> None:
        self.config = config
        self.engine = engine
        self.cache = JsonFileCache(config.ocr.cache_dir)
        self.checkpoints = JsonFileCache(config.ocr.checkpoint_dir)

    def process(self, path: str | Path) -> OCRDocument:
        document = validate_document(path, self.config.ingestion)
        pages: list[OCRPage] = []
        for page_input in iter_document_pages(document, self.config.ingestion):
            key = cache_key(
                document.sha256,
                page_input.page_number,
                self.config.config_hash,
                self.engine.version,
            )
            cached = self.cache.get(key) or self.checkpoints.get(key)
            if cached:
                page = OCRPage.model_validate({**cached, "cache_hit": True})
                pages.append(page)
                continue
            if page_input.native_text is not None:
                result = OCRProviderResult(
                    text=page_input.native_text.strip(), words=(), mean_confidence=1.0
                )
                source: Literal["native_text", "ocr", "multimodal"] = "native_text"
                engine_name = "pypdf"
                engine_version = "runtime"
            else:
                if page_input.image is None:
                    raise RuntimeError(f"Page {page_input.page_number} has no usable input")
                result = self.engine.recognize(page_input.image)
                source = "ocr"
                engine_name = self.engine.name
                engine_version = self.engine.version
            provenance = Provenance(
                document_id=document.document_id,
                page_number=page_input.page_number,
                source=source,
                engine=engine_name,
                engine_version=engine_version,
                config_hash=self.config.config_hash,
                confidence=result.mean_confidence,
            )
            page = OCRPage(
                page_number=page_input.page_number,
                text=result.text,
                words=result.words,
                provenance=(provenance,),
                quality=_quality(result.text, result.mean_confidence, self.config),
            )
            payload = page.model_dump(mode="json")
            self.cache.put(key, payload)
            self.checkpoints.put(key, payload)
            pages.append(page)
        return OCRDocument(
            document_id=document.document_id,
            sha256=document.sha256,
            mime_type=document.mime_type,
            pages=tuple(pages),
        )

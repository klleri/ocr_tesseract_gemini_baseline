"""Typed configuration loaded from a profile and environment overrides."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Literal

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class IngestionConfig(StrictModel):
    allowed_extensions: tuple[str, ...] = (".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff")
    max_size_mb: int = Field(default=50, gt=0)
    native_text_min_chars: int = Field(default=40, ge=0)
    native_text_min_alnum_ratio: float = Field(default=0.5, ge=0, le=1)
    render_dpi: int = Field(default=300, ge=72, le=600)


class PreprocessingConfig(StrictModel):
    enabled: bool = True
    auto_rotate: bool = True
    deskew: bool = True
    denoise: bool = True
    contrast: bool = True
    adaptive_threshold: bool = False
    resize_factor: float = Field(default=1.0, ge=0.5, le=4)


class OCRConfig(StrictModel):
    provider: Literal["tesseract"] = "tesseract"
    language: str = "eng"
    psm: int = Field(default=6, ge=0, le=13)
    oem: int = Field(default=3, ge=0, le=3)
    tesseract_cmd: str | None = None
    min_chars: int = Field(default=20, ge=0)
    min_confidence: float = Field(default=0.45, ge=0, le=1)
    max_invalid_ratio: float = Field(default=0.15, ge=0, le=1)
    cache_dir: Path = Path(".cache/ocr")
    checkpoint_dir: Path = Path(".checkpoints")


class LLMConfig(StrictModel):
    provider: Literal["gemini", "local", "disabled"] = "disabled"
    model: str = "gemini-2.5-flash"
    api_key_env: str = "GEMINI_API_KEY"
    timeout_seconds: float = Field(default=60, gt=0)
    max_retries: int = Field(default=2, ge=0, le=5)
    max_chars_per_batch: int = Field(default=24000, ge=1000)
    local_url: str = "http://127.0.0.1:11434/api/generate"


class RAGConfig(StrictModel):
    enabled: bool = False
    strategy: Literal["lexical", "semantic", "hybrid", "hybrid_rerank"] = "hybrid"
    chunk_tokens: int = Field(default=300, ge=20)
    overlap_tokens: int = Field(default=40, ge=0)
    top_k: int = Field(default=5, ge=1, le=50)
    min_relevance: float = Field(default=0.1, ge=0, le=1)
    lexical_weight: float = Field(default=0.5, ge=0, le=1)
    semantic_weight: float = Field(default=0.5, ge=0, le=1)
    mmr_lambda: float = Field(default=0.7, ge=0, le=1)
    knowledge_domain: str = "generic"


class ObservabilityConfig(StrictModel):
    log_level: str = "INFO"
    log_path: Path | None = Path("output/operations.jsonl")
    estimated_input_cost_per_million: float = Field(default=0, ge=0)
    estimated_output_cost_per_million: float = Field(default=0, ge=0)


class AppConfig(StrictModel):
    profile_name: str = "profile_generic"
    profile_version: str = "1.0"
    schema_path: Path = Path("schemas/generic_document.json")
    prompt_version: str = "generic-extraction-v1"
    validator_modules: tuple[str, ...] = ()
    output_dir: Path = Path("output")
    ingestion: IngestionConfig = IngestionConfig()
    preprocessing: PreprocessingConfig = PreprocessingConfig()
    ocr: OCRConfig = OCRConfig()
    llm: LLMConfig = LLMConfig()
    rag: RAGConfig = RAGConfig()
    observability: ObservabilityConfig = ObservabilityConfig()

    @property
    def config_hash(self) -> str:
        payload = json.dumps(self.model_dump(mode="json"), sort_keys=True).encode()
        return hashlib.sha256(payload).hexdigest()[:16]

    @classmethod
    def load(cls, profile_path: str | Path | None = None) -> AppConfig:
        load_dotenv(override=False)
        profile_value = (
            profile_path
            if profile_path is not None
            else os.getenv("DI_PROFILE", "configs/profiles/profile_generic.yaml")
        )
        selected = Path(profile_value)
        data = yaml.safe_load(selected.read_text(encoding="utf-8")) or {}
        if output := os.getenv("DI_OUTPUT_DIR"):
            data["output_dir"] = output
        if level := os.getenv("DI_LOG_LEVEL"):
            data.setdefault("observability", {})["log_level"] = level
        if tess := os.getenv("TESSERACT_CMD"):
            data.setdefault("ocr", {})["tesseract_cmd"] = tess
        return cls.model_validate(data)

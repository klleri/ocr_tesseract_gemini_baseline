"""High-level facade composed exclusively from replaceable providers."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from document_intelligence.config import AppConfig
from document_intelligence.extraction import StructuredExtractor
from document_intelligence.extraction.service import load_schema
from document_intelligence.llm import GeminiProvider, LLMProvider, LocalProvider
from document_intelligence.models import ExtractionResult, OCRDocument
from document_intelligence.observability import OperationLogger
from document_intelligence.ocr import OCRPipeline, TesseractEngine


class DocumentPipeline:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.logger = OperationLogger(config.observability.log_path, config.observability.log_level)
        self.ocr = OCRPipeline(config, TesseractEngine(config.ocr, config.preprocessing))

    def process_ocr(self, path: str | Path) -> OCRDocument:
        with self.logger.span("ocr_pipeline"):
            return self.ocr.process(path)

    def extract(
        self,
        document: OCRDocument,
        schema: dict[str, Any] | str | Path | None = None,
    ) -> ExtractionResult:
        if isinstance(schema, dict):
            loaded_schema = schema
        else:
            loaded_schema = load_schema(schema or self.config.schema_path)
        if self.config.llm.provider == "gemini":
            provider: LLMProvider = GeminiProvider(self.config.llm)
        elif self.config.llm.provider == "local":
            provider = LocalProvider(self.config.llm)
        else:
            raise RuntimeError("Structured extraction requires llm.provider=gemini or local")
        return StructuredExtractor(self.config, provider, self.logger).extract(
            document, loaded_schema
        )

    def write_outputs(
        self, source: Path, document: OCRDocument, extraction: ExtractionResult | None = None
    ) -> list[Path]:
        self.config.output_dir.mkdir(parents=True, exist_ok=True)
        outputs: list[Path] = []
        text_path = self.config.output_dir / f"{source.stem}__ocr.txt"
        text_path.write_text(document.marked_text, encoding="utf-8")
        outputs.append(text_path)
        audit_path = self.config.output_dir / f"{source.stem}__ocr.json"
        audit_path.write_text(document.model_dump_json(indent=2), encoding="utf-8")
        outputs.append(audit_path)
        if extraction:
            fields_path = self.config.output_dir / f"{source.stem}__fields.json"
            fields_path.write_text(extraction.model_dump_json(indent=2), encoding="utf-8")
            outputs.append(fields_path)
        return outputs

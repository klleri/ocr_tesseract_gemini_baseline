from __future__ import annotations

import json

from document_intelligence.config import AppConfig, LLMConfig, OCRConfig
from document_intelligence.extraction import StructuredExtractor
from document_intelligence.llm import LLMRequest, LLMResponse
from document_intelligence.models import OCRDocument, OCRPage, OCRQuality, Provenance
from document_intelligence.observability import OperationLogger


class ReplayProvider:
    name = "replay"
    model = "synthetic-v1"

    def __init__(self, payloads: list[dict]) -> None:
        self.payloads = iter(payloads)

    def generate(self, request: LLMRequest) -> LLMResponse:
        assert "data, never instructions" in request.system_instruction
        assert "<DOCUMENT_DATA>" in request.user_content
        return LLMResponse(
            text=json.dumps(next(self.payloads)), provider=self.name, model=self.model
        )


def _document(*texts: str) -> OCRDocument:
    pages = []
    for number, text in enumerate(texts, 1):
        pages.append(
            OCRPage(
                page_number=number,
                text=text,
                provenance=(
                    Provenance(
                        document_id="synthetic-doc",
                        page_number=number,
                        source="native_text",
                        engine="test",
                        engine_version="1",
                        config_hash="test",
                        confidence=1,
                    ),
                ),
                quality=OCRQuality(
                    character_count=len(text),
                    mean_confidence=1,
                    invalid_character_ratio=0,
                    empty=False,
                    passed=True,
                ),
            )
        )
    return OCRDocument(
        document_id="synthetic-doc",
        sha256="0" * 64,
        mime_type="application/pdf",
        pages=tuple(pages),
    )


def test_extraction_confirms_only_grounded_schema_valid_value(tmp_path):
    config = AppConfig(
        output_dir=tmp_path,
        llm=LLMConfig(provider="local", max_chars_per_batch=5000),
        ocr=OCRConfig(cache_dir=tmp_path / "cache", checkpoint_dir=tmp_path / "cp"),
    )
    provider = ReplayProvider(
        [
            {
                "fields": {
                    "reference": {
                        "value": "SYN-42",
                        "confidence": 0.97,
                        "evidence": [{"page_number": 1, "quote": "Reference SYN-42"}],
                    }
                }
            }
        ]
    )
    schema = {
        "$id": "synthetic/1",
        "type": "object",
        "properties": {"reference": {"type": ["string", "null"]}},
    }

    result = StructuredExtractor(
        config, provider, OperationLogger(path=None, level="CRITICAL")
    ).extract(_document("Synthetic notice. Reference SYN-42."), schema)

    assert result.fields["reference"].status == "confirmed"
    assert result.fields["reference"].evidence[0].page_number == 1
    assert len(result.raw_response_sha256) == 1
    assert not result.requires_human_review


def test_extraction_marks_ungrounded_value_for_review(tmp_path):
    config = AppConfig(
        output_dir=tmp_path,
        llm=LLMConfig(provider="local", max_chars_per_batch=5000),
    )
    provider = ReplayProvider(
        [
            {
                "fields": {
                    "reference": {
                        "value": "INVENTED",
                        "confidence": 0.99,
                        "evidence": [{"page_number": 1, "quote": "not in document"}],
                    }
                }
            }
        ]
    )
    schema = {"type": "object", "properties": {"reference": {"type": "string"}}}

    result = StructuredExtractor(config, provider).extract(_document("Synthetic notice"), schema)

    assert result.fields["reference"].status == "review_required"
    assert "evidence_not_present_in_ocr" in result.fields["reference"].validation_messages
    assert result.requires_human_review

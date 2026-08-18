from __future__ import annotations

from document_intelligence.config import AppConfig, OCRConfig
from document_intelligence.ingestion import PageInput
from document_intelligence.models import BoundingBox, OCRWord
from document_intelligence.ocr.base import OCRProviderResult
from document_intelligence.ocr.pipeline import OCRPipeline


class FakeEngine:
    name = "fake-ocr"
    version = "1.2.3"

    def __init__(self) -> None:
        self.calls = 0

    def recognize(self, image):
        self.calls += 1
        return OCRProviderResult(
            text="Synthetic OCR page",
            words=(
                OCRWord(
                    text="Synthetic",
                    confidence=0.9,
                    bounding_box=BoundingBox(x=1, y=2, width=30, height=10),
                ),
            ),
            mean_confidence=0.9,
        )


def test_ocr_is_page_oriented_and_resumes_from_cache(tmp_path, monkeypatch):
    source = tmp_path / "synthetic.png"
    source.write_bytes(b"\x89PNG\r\n\x1a\nsynthetic fixture")
    config = AppConfig(
        ocr=OCRConfig(
            min_chars=1,
            cache_dir=tmp_path / "cache",
            checkpoint_dir=tmp_path / "checkpoints",
        )
    )
    fake_image = object()
    monkeypatch.setattr(
        "document_intelligence.ocr.pipeline.iter_document_pages",
        lambda _document, _config: iter([PageInput(page_number=1, image=fake_image)]),
    )
    engine = FakeEngine()
    pipeline = OCRPipeline(config, engine)

    first = pipeline.process(source)
    second = pipeline.process(source)

    assert engine.calls == 1
    assert first.pages[0].cache_hit is False
    assert second.pages[0].cache_hit is True
    assert first.pages[0].provenance[0].page_number == 1
    assert first.pages[0].quality.passed
    assert "--- PAGE 1 ---" in first.marked_text


def test_native_text_skips_ocr(tmp_path, monkeypatch):
    source = tmp_path / "synthetic.pdf"
    source.write_bytes(b"%PDF-1.7 synthetic fixture")
    config = AppConfig(
        ocr=OCRConfig(
            min_chars=1,
            cache_dir=tmp_path / "cache",
            checkpoint_dir=tmp_path / "checkpoints",
        )
    )
    monkeypatch.setattr(
        "document_intelligence.ocr.pipeline.iter_document_pages",
        lambda _document, _config: iter(
            [PageInput(page_number=1, native_text="Reliable synthetic native text")]
        ),
    )
    engine = FakeEngine()

    result = OCRPipeline(config, engine).process(source)

    assert engine.calls == 0
    assert result.pages[0].provenance[0].source == "native_text"

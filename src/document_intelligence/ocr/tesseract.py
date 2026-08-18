"""Tesseract adapter with word confidence and bounding boxes."""

from __future__ import annotations

import shutil
from typing import Any

from document_intelligence.config import OCRConfig, PreprocessingConfig
from document_intelligence.models import BoundingBox, OCRWord
from document_intelligence.ocr.base import OCRProviderResult
from document_intelligence.preprocessing import preprocess_image


class TesseractEngine:
    def __init__(self, ocr_config: OCRConfig, preprocessing: PreprocessingConfig) -> None:
        self.config = ocr_config
        self.preprocessing = preprocessing

    @property
    def name(self) -> str:
        return "tesseract"

    @property
    def version(self) -> str:
        try:
            import pytesseract

            return str(pytesseract.get_tesseract_version()).splitlines()[0]
        except Exception:  # pragma: no cover - host-specific executable state
            return "unavailable"

    def recognize(self, image: Any) -> OCRProviderResult:
        try:
            import pytesseract
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("Install the 'ocr' extra to use Tesseract") from exc
        if self.config.tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = self.config.tesseract_cmd
        elif shutil.which("tesseract") is None:
            raise RuntimeError("Tesseract executable not found; configure TESSERACT_CMD")
        processed = preprocess_image(image, self.preprocessing)
        try:
            data = pytesseract.image_to_data(
                processed,
                lang=self.config.language,
                config=f"--psm {self.config.psm} --oem {self.config.oem}",
                output_type=pytesseract.Output.DICT,
            )
        finally:
            processed.close()
        words: list[OCRWord] = []
        line_tokens: list[str] = []
        lines: list[str] = []
        last_line: tuple[int, int, int] | None = None
        for index, raw_text in enumerate(data["text"]):
            text = str(raw_text).strip()
            if not text:
                continue
            confidence = max(float(data["conf"][index]), 0) / 100
            line_key = (
                int(data["block_num"][index]),
                int(data["par_num"][index]),
                int(data["line_num"][index]),
            )
            if last_line is not None and line_key != last_line and line_tokens:
                lines.append(" ".join(line_tokens))
                line_tokens = []
            line_tokens.append(text)
            last_line = line_key
            words.append(
                OCRWord(
                    text=text,
                    confidence=confidence,
                    bounding_box=BoundingBox(
                        x=int(data["left"][index]),
                        y=int(data["top"][index]),
                        width=int(data["width"][index]),
                        height=int(data["height"][index]),
                    ),
                )
            )
        if line_tokens:
            lines.append(" ".join(line_tokens))
        mean = sum(word.confidence for word in words) / len(words) if words else 0
        return OCRProviderResult(text="\n".join(lines), words=tuple(words), mean_confidence=mean)

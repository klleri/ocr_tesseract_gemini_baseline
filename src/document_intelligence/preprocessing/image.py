"""Configurable, non-destructive image preprocessing."""

from __future__ import annotations

from typing import Any

from document_intelligence.config import PreprocessingConfig


def preprocess_image(original: Any, config: PreprocessingConfig) -> Any:
    """Return a processed copy. The caller retains and closes the original image."""
    if not config.enabled:
        return original.copy()
    try:
        import cv2
        import numpy as np
        from PIL import Image
    except ImportError as exc:  # pragma: no cover - depends on optional OCR extras
        raise RuntimeError("Install the 'ocr' extra to preprocess images") from exc

    rgb = np.array(original.convert("RGB"))
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    if config.auto_rotate:
        # Orientation detection is delegated to Tesseract when available; failures
        # are intentionally non-fatal because OSD requires separate language data.
        try:
            import pytesseract

            orientation = pytesseract.image_to_osd(gray, output_type=pytesseract.Output.DICT)
            rotation = int(orientation.get("rotate", 0))
            if rotation:
                rotation_map = {
                    90: cv2.ROTATE_90_CLOCKWISE,
                    180: cv2.ROTATE_180,
                    270: cv2.ROTATE_90_COUNTERCLOCKWISE,
                }
                if rotation in rotation_map:
                    gray = cv2.rotate(gray, rotation_map[rotation])
        except (RuntimeError, ValueError):
            pass
    if config.deskew:
        coordinates = np.column_stack(np.where(gray < 250))
        if coordinates.size:
            angle = cv2.minAreaRect(coordinates.astype(np.float32))[-1]
            angle = -(90 + angle) if angle < -45 else -angle
            if 0.1 < abs(angle) < 15:
                height, width = gray.shape[:2]
                matrix = cv2.getRotationMatrix2D((width / 2, height / 2), angle, 1.0)
                gray = cv2.warpAffine(
                    gray, matrix, (width, height), flags=cv2.INTER_CUBIC, borderValue=255
                )
    if config.denoise:
        gray = cv2.medianBlur(gray, 3)
    if config.contrast:
        gray = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
    if config.adaptive_threshold:
        gray = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 11
        )
    if config.resize_factor != 1:
        gray = cv2.resize(
            gray,
            None,
            fx=config.resize_factor,
            fy=config.resize_factor,
            interpolation=cv2.INTER_CUBIC,
        )
    return Image.fromarray(gray)

"""Safe document validation and lazy page ingestion."""

from __future__ import annotations

import hashlib
import mimetypes
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from document_intelligence.config import IngestionConfig

MIME_BY_EXTENSION = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".tif": "image/tiff",
    ".tiff": "image/tiff",
}


@dataclass(frozen=True)
class ValidatedDocument:
    path: Path
    document_id: str
    sha256: str
    mime_type: str
    size_bytes: int


@dataclass
class PageInput:
    page_number: int
    native_text: str | None = None
    image: Any | None = None


def _sniff_mime(path: Path) -> str:
    with path.open("rb") as stream:
        header = stream.read(16)
    if header.startswith(b"%PDF-"):
        return "application/pdf"
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if header.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if header.startswith((b"II*\x00", b"MM\x00*")):
        return "image/tiff"
    return mimetypes.guess_type(path.name)[0] or "application/octet-stream"


def validate_document(path: str | Path, config: IngestionConfig) -> ValidatedDocument:
    candidate = Path(path).expanduser().resolve(strict=True)
    if not candidate.is_file():
        raise ValueError(f"Input is not a regular file: {candidate}")
    extension = candidate.suffix.lower()
    if extension not in config.allowed_extensions:
        raise ValueError(f"Unsupported extension: {extension}")
    size = candidate.stat().st_size
    if size == 0:
        raise ValueError("Input file is empty")
    if size > config.max_size_mb * 1024 * 1024:
        raise ValueError(f"Input exceeds {config.max_size_mb} MiB")
    expected_mime = MIME_BY_EXTENSION.get(extension)
    detected_mime = _sniff_mime(candidate)
    if expected_mime != detected_mime:
        raise ValueError(
            f"MIME mismatch: extension {extension} expects {expected_mime}, got {detected_mime}"
        )
    digest = hashlib.sha256()
    with candidate.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    sha256 = digest.hexdigest()
    return ValidatedDocument(
        path=candidate,
        document_id=sha256[:16],
        sha256=sha256,
        mime_type=detected_mime,
        size_bytes=size,
    )


def _native_text_is_reliable(text: str, config: IngestionConfig) -> bool:
    stripped = text.strip()
    if len(stripped) < config.native_text_min_chars:
        return False
    alnum = sum(char.isalnum() for char in stripped)
    return alnum / max(len(stripped), 1) >= config.native_text_min_alnum_ratio


def iter_document_pages(
    document: ValidatedDocument, config: IngestionConfig
) -> Iterator[PageInput]:
    """Yield one page at a time; raster images are released after each yield."""
    if document.mime_type != "application/pdf":
        from PIL import Image

        with Image.open(document.path) as source:
            image = source.copy()
        try:
            yield PageInput(page_number=1, image=image)
        finally:
            image.close()
        return

    import pypdfium2 as pdfium
    from pypdf import PdfReader

    reader = PdfReader(document.path)
    pdf = pdfium.PdfDocument(document.path)
    try:
        for index, page in enumerate(reader.pages):
            native = page.extract_text() or ""
            if _native_text_is_reliable(native, config):
                yield PageInput(page_number=index + 1, native_text=native)
                continue
            pdf_page = pdf[index]
            bitmap = None
            image = None
            try:
                bitmap = pdf_page.render(scale=config.render_dpi / 72)
                image = bitmap.to_pil()
                yield PageInput(page_number=index + 1, image=image)
            finally:
                if image is not None:
                    image.close()
                if bitmap is not None:
                    bitmap.close()
                pdf_page.close()
    finally:
        pdf.close()

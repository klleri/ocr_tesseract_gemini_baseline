"""Token-aware-ish deterministic chunking with parent title preservation."""

from __future__ import annotations

import hashlib
import re

from document_intelligence.models import Chunk, OCRDocument

TOKEN_RE = re.compile(r"\w+|[^\w\s]", re.UNICODE)


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


def chunk_text(
    text: str,
    *,
    document_id: str,
    page_number: int | None,
    max_tokens: int,
    overlap_tokens: int,
    title: str | None = None,
    version: str = "1",
) -> list[Chunk]:
    words = text.split()
    if not words:
        return []
    step = max(max_tokens - overlap_tokens, 1)
    chunks: list[Chunk] = []
    for start in range(0, len(words), step):
        part = " ".join(words[start : start + max_tokens]).strip()
        if not part or (title and part.casefold() == title.casefold()):
            continue
        raw_id = f"{document_id}:{page_number}:{start}:{version}:{part}".encode()
        chunks.append(
            Chunk(
                chunk_id=hashlib.sha256(raw_id).hexdigest()[:20],
                text=part,
                document_id=document_id,
                page_number=page_number,
                title=title,
                version=version,
            )
        )
        if start + max_tokens >= len(words):
            break
    return chunks


def chunk_document(document: OCRDocument, max_tokens: int, overlap_tokens: int) -> list[Chunk]:
    chunks: list[Chunk] = []
    for page in document.pages:
        chunks.extend(
            chunk_text(
                page.text,
                document_id=document.document_id,
                page_number=page.page_number,
                max_tokens=max_tokens,
                overlap_tokens=overlap_tokens,
            )
        )
    return chunks


__all__ = ["chunk_document", "chunk_text", "tokenize"]

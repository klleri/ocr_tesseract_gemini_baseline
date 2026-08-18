"""Versioned ingestion for public, synthetic or anonymized knowledge files."""

from __future__ import annotations

from pathlib import Path

from document_intelligence.chunking import chunk_text
from document_intelligence.models import Chunk


def load_knowledge_base(
    root: str | Path, domain: str, *, max_tokens: int = 300, overlap_tokens: int = 40
) -> list[Chunk]:
    domain_root = (Path(root) / domain).resolve()
    knowledge_root = Path(root).resolve()
    if knowledge_root not in domain_root.parents:
        raise ValueError("Knowledge domain escapes configured root")
    chunks: list[Chunk] = []
    if not domain_root.exists():
        return chunks
    for path in sorted(domain_root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in {".md", ".txt", ".json"}:
            continue
        text = path.read_text(encoding="utf-8")
        title = next(
            (line.lstrip("# ").strip() for line in text.splitlines() if line.startswith("#")),
            path.stem,
        )
        chunks.extend(
            chunk_text(
                text,
                document_id=f"kb:{domain}:{path.relative_to(domain_root).as_posix()}",
                page_number=None,
                max_tokens=max_tokens,
                overlap_tokens=overlap_tokens,
                title=title,
                version=str(path.stat().st_mtime_ns),
            )
        )
    return chunks

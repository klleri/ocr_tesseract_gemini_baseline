"""Embedding protocol and deterministic local hashing embedding baseline."""

from __future__ import annotations

import hashlib
import math
from typing import Protocol

from document_intelligence.chunking import tokenize
from document_intelligence.models import Chunk, RetrievalResult, RetrievedChunk


class Embedder(Protocol):
    @property
    def version(self) -> str: ...

    def embed(self, text: str) -> list[float]: ...


class HashingEmbedder:
    """Offline baseline; replace through the Embedder protocol for production."""

    def __init__(self, dimensions: int = 256) -> None:
        self.dimensions = dimensions

    @property
    def version(self) -> str:
        return f"hashing-v1-{self.dimensions}"

    def embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        for token in tokenize(text):
            digest = hashlib.sha256(token.encode()).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimensions
            sign = 1 if digest[4] & 1 else -1
            vector[index] += sign
        norm = math.sqrt(sum(value * value for value in vector)) or 1
        return [value / norm for value in vector]


def cosine(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right, strict=True))


class SemanticRetriever:
    def __init__(self, chunks: list[Chunk], embedder: Embedder) -> None:
        self.chunks = chunks
        self.embedder = embedder
        self.vectors = [embedder.embed(chunk.text) for chunk in chunks]

    def search(
        self,
        query: str,
        *,
        top_k: int = 5,
        min_score: float = 0,
        filters: dict[str, str] | None = None,
    ) -> RetrievalResult:
        query_vector = self.embedder.embed(query)
        scored: list[RetrievedChunk] = []
        for chunk, vector in zip(self.chunks, self.vectors, strict=True):
            if filters and any(chunk.metadata.get(key) != value for key, value in filters.items()):
                continue
            score = max(cosine(query_vector, vector), 0)
            if score >= min_score and score > 0:
                scored.append(RetrievedChunk(chunk=chunk, score=score, semantic_score=score))
        scored.sort(key=lambda item: (-item.score, item.chunk.chunk_id))
        selected = tuple(scored[:top_k])
        return RetrievalResult(
            query=query, strategy="semantic", chunks=selected, no_evidence=not selected
        )

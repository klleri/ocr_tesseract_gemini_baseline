"""Small in-memory BM25 index suitable for reproducible demos and tests."""

from __future__ import annotations

import math
from collections import Counter

from document_intelligence.chunking import tokenize
from document_intelligence.models import Chunk, RetrievalResult, RetrievedChunk


class LexicalRetriever:
    def __init__(self, chunks: list[Chunk], *, k1: float = 1.5, b: float = 0.75) -> None:
        self.chunks = chunks
        self.k1 = k1
        self.b = b
        self.tokens = [tokenize(chunk.text) for chunk in chunks]
        self.avg_length = sum(map(len, self.tokens)) / max(len(self.tokens), 1)
        self.document_frequency = Counter(token for tokens in self.tokens for token in set(tokens))

    def search(
        self,
        query: str,
        *,
        top_k: int = 5,
        min_score: float = 0,
        filters: dict[str, str] | None = None,
    ) -> RetrievalResult:
        query_tokens = tokenize(query)
        scored: list[RetrievedChunk] = []
        total = len(self.chunks)
        for chunk, tokens in zip(self.chunks, self.tokens, strict=True):
            if filters and any(chunk.metadata.get(key) != value for key, value in filters.items()):
                continue
            frequencies = Counter(tokens)
            score = 0.0
            for token in query_tokens:
                df = self.document_frequency[token]
                if not df:
                    continue
                idf = math.log(1 + (total - df + 0.5) / (df + 0.5))
                tf = frequencies[token]
                denominator = tf + self.k1 * (
                    1 - self.b + self.b * len(tokens) / max(self.avg_length, 1)
                )
                score += idf * tf * (self.k1 + 1) / max(denominator, 1e-9)
            if score >= min_score and score > 0:
                scored.append(RetrievedChunk(chunk=chunk, score=score, lexical_score=score))
        scored.sort(key=lambda item: (-item.score, item.chunk.chunk_id))
        selected = tuple(scored[:top_k])
        return RetrievalResult(
            query=query, strategy="lexical", chunks=selected, no_evidence=not selected
        )

"""Normalized hybrid retrieval, lightweight reranking, deduplication and MMR."""

from __future__ import annotations

from document_intelligence.chunking import tokenize
from document_intelligence.models import RetrievalResult, RetrievedChunk
from document_intelligence.rag.lexical import LexicalRetriever
from document_intelligence.rag.semantic import SemanticRetriever


def _normalize(values: dict[str, float]) -> dict[str, float]:
    if not values:
        return {}
    low, high = min(values.values()), max(values.values())
    if high == low:
        return {key: 1.0 for key in values}
    return {key: (value - low) / (high - low) for key, value in values.items()}


def _jaccard(left: str, right: str) -> float:
    a, b = set(tokenize(left)), set(tokenize(right))
    return len(a & b) / max(len(a | b), 1)


class HybridRetriever:
    def __init__(self, lexical: LexicalRetriever, semantic: SemanticRetriever) -> None:
        self.lexical = lexical
        self.semantic = semantic

    def search(
        self,
        query: str,
        *,
        top_k: int = 5,
        min_score: float = 0.1,
        lexical_weight: float = 0.5,
        semantic_weight: float = 0.5,
        rerank: bool = False,
        mmr_lambda: float = 0.7,
        filters: dict[str, str] | None = None,
    ) -> RetrievalResult:
        breadth = max(top_k * 4, 10)
        lexical = self.lexical.search(query, top_k=breadth, filters=filters)
        semantic = self.semantic.search(query, top_k=breadth, filters=filters)
        by_id = {item.chunk.chunk_id: item.chunk for item in (*lexical.chunks, *semantic.chunks)}
        lexical_scores = _normalize({item.chunk.chunk_id: item.score for item in lexical.chunks})
        semantic_scores = _normalize({item.chunk.chunk_id: item.score for item in semantic.chunks})
        candidates: list[RetrievedChunk] = []
        query_tokens = set(tokenize(query))
        for chunk_id, chunk in by_id.items():
            lex = lexical_scores.get(chunk_id, 0)
            sem = semantic_scores.get(chunk_id, 0)
            base = lexical_weight * lex + semantic_weight * sem
            overlap = len(query_tokens & set(tokenize(chunk.text))) / max(len(query_tokens), 1)
            rerank_score = overlap if rerank else 0
            score = 0.8 * base + 0.2 * rerank_score if rerank else base
            if score >= min_score:
                candidates.append(
                    RetrievedChunk(
                        chunk=chunk,
                        score=score,
                        lexical_score=lex,
                        semantic_score=sem,
                        rerank_score=rerank_score,
                    )
                )
        selected: list[RetrievedChunk] = []
        while candidates and len(selected) < top_k:
            best = max(
                candidates,
                key=lambda item: mmr_lambda * item.score
                - (1 - mmr_lambda)
                * max(
                    (_jaccard(item.chunk.text, chosen.chunk.text) for chosen in selected),
                    default=0,
                ),
            )
            selected.append(best)
            candidates.remove(best)
        strategy = "hybrid_rerank" if rerank else "hybrid"
        return RetrievalResult(
            query=query, strategy=strategy, chunks=tuple(selected), no_evidence=not selected
        )

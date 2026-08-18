from document_intelligence.models import Chunk
from document_intelligence.rag import (
    HashingEmbedder,
    HybridRetriever,
    LexicalRetriever,
    SemanticRetriever,
)


def test_hybrid_retrieval_returns_relevant_citation_and_deduplicates():
    chunks = [
        Chunk(chunk_id="a", text="invoice total amount due", document_id="synthetic"),
        Chunk(chunk_id="b", text="meeting agenda and attendees", document_id="synthetic"),
        Chunk(chunk_id="c", text="total payable amount", document_id="synthetic"),
    ]
    lexical = LexicalRetriever(chunks)
    semantic = SemanticRetriever(chunks, HashingEmbedder(64))

    result = HybridRetriever(lexical, semantic).search(
        "invoice amount", top_k=2, min_score=0, rerank=True
    )

    assert not result.no_evidence
    assert result.chunks[0].chunk.chunk_id == "a"
    assert len({item.chunk.chunk_id for item in result.chunks}) == len(result.chunks)


def test_retrieval_has_explicit_no_evidence():
    retriever = LexicalRetriever([Chunk(chunk_id="a", text="alpha beta", document_id="synthetic")])

    result = retriever.search("unrelated-token")

    assert result.no_evidence
    assert result.chunks == ()

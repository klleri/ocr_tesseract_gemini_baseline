# RAG

Há dois corpora distintos:

1. `knowledge_base/<dominio>`: regras, glossários e orientação pública/sintética;
2. chunks do `OCRDocument`: páginas que podem sustentar um campo.

Chunking preserva document ID, página, título, seção, versão e metadata; elimina vazio
e chunk composto só pelo título. O índice lexical usa BM25. O índice semântico da demo
usa hashing estável atrás de `Embedder`; substitua-o por embeddings reais para produção.

Busca híbrida normaliza scores, combina pesos, deduplica por `chunk_id`, aplica
reranking lexical opcional e seleciona diversidade por MMR. `min_relevance` produz
`no_evidence` explícito. Filtros de metadata estão nos retrievers.

`rag.enabled=false` garante A/B. Estratégias: `lexical`, `semantic`, `hybrid` e
`hybrid_rerank`. Contexto de conhecimento orienta interpretação, mas `verify_evidence`
aceita somente trecho presente na página OCR do documento.

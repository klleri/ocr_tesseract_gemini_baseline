# Synthetic benchmark report

> These numbers describe two bundled synthetic fixtures only; they are not a claim
> about real documents.

- OCR CER: 0.0152
- OCR WER: 0.1250
- Extraction F1: 0.7500
- Extraction hallucination rate: 0.2500
- RAG MRR: 1.0000
- RAG NDCG: 0.9599

## Retrieval A/B

| strategy | Recall@K | Precision@K | MRR | NDCG |
|---|---:|---:|---:|---:|
| lexical | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| semantic | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| hybrid | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| hybrid_rerank | 1.0000 | 1.0000 | 1.0000 | 1.0000 |

The corpus is intentionally trivial; equal scores only prove that each path executes.
Run the benchmark against a reviewed dataset before making a model choice.

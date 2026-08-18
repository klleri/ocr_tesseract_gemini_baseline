# Evaluation

O comando `document-intelligence benchmark` lê um dataset versionado e gera Markdown
e JSON. O runner incluído recusa datasets que não estejam marcados como `synthetic`;
isso previne o uso acidental de material privado na demo.

O último relatório versionado está em `docs/benchmarks/synthetic_v1/`.

Métricas implementadas:

- OCR: CER, WER, caracteres/s, páginas/min, confidence média, página vazia;
- extração: exact match normalizado, precision, recall, F1 por campo, cobertura,
  unsupported/evidence e hallucination rate;
- RAG: Recall@K, Precision@K, MRR, NDCG e citation hit;
- operação: latência, tokens, retries e erro por provider em JSONL.

O dataset `synthetic_v1` é uma smoke fixture de dois casos, não ground truth suficiente.
O próximo benchmark válido deve ter 50–100 documentos públicos/anonimizados revisados,
queries, chunks esperados e campos esperados, além de matrizes A/B por profile.

# Implementation log

## 1. Auditoria

Arquivo: `docs/AUDITORIA_INICIAL.md`. Leitura integral do baseline; nenhum teste
existia. Risco principal: mistura de SDK Gemini legado/moderno.

## 2. Arquitetura e OCR

Package, models, config, profiles, ingestão, preprocess, OCR, cache e checkpoint.
`compileall` passou. Risco restante: OCR real depende do binário/idiomas do host.

## 3. Extraction/RAG/validation

Providers Gemini/local, lotes, schema, evidência, conflitos, BM25, embedding protocol,
híbrido/rerank/MMR e plugins. Testes usam replay, sem chamada externa.

## 4. Evaluation/observability/demo

Benchmark sintético, JSONL allowlist e FastAPI local. Um bug de agregação Recall@K foi
detectado e corrigido pela suíte.

## 5. Engineering quality

Resultado final registrado em 2026-08-17: 17 testes passaram; cobertura do package
64%; Ruff passou; MyPy strict passou em 37 módulos; benchmark e smoke tests de imports,
SDK Gemini e health endpoint passaram. OCR real não foi executado porque o binário
Tesseract não está instalado no host; esse risco permanece explícito.

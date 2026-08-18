# Architecture

O sistema usa arquitetura hexagonal leve. Models Pydantic em `models/` são o contrato;
OCR, LLM e embeddings entram por `Protocol`. A fachada `DocumentPipeline` compõe os
adapters selecionados pelo profile.

## Limites

1. **Ingestion** valida bytes e produz `PageInput` lazy.
2. **Preprocessing/OCR** produz `OCRPage` com proveniência e quality gate.
3. **Chunking/RAG** cria chunks versionados e citações com metadata.
4. **Extraction** limita lotes, solicita JSON Schema e consolida conflitos.
5. **Validation** confirma tipo/evidência no núcleo e chama apenas plugins do profile.
6. **Storage/observability** separam conteúdo auditável de logs sem conteúdo.

`configs/profiles` pode mudar schema, provider, RAG e plugins sem importar domínio no
package. O cache é local para tornar a demo reproduzível; um storage remoto pode
implementar o mesmo limite sem mudar OCR/extraction.

## Fluxo de estado

`received -> validated -> native_text|rasterized -> ocr_complete -> quality_checked ->
retrieved|rag_disabled -> extracted -> validated -> review|complete`.

Falha após uma página não invalida checkpoints anteriores. Falha de provider nunca é
convertida silenciosamente em objeto vazio.

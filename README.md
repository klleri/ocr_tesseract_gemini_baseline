# Document Intelligence Pipeline

Pipeline de portfólio, independente de domínio, para transformar PDFs e imagens em
OCR auditável, campos estruturados com evidência e recuperação híbrida. O projeto
prioriza proveniência, retomada, medição e falha explícita — não promessas de qualidade
sem benchmark.

> Use apenas documentos públicos, sintéticos ou anonimizados. O dataset incluído é
> sintético e seus números não representam desempenho em produção.

## O problema resolvido

OCR isolado não basta: PDFs podem ter texto nativo ou páginas escaneadas, modelos
podem truncar JSON ou inventar valores, documentos longos excedem contexto, e uma
resposta sem página/trecho não é auditável. Este pipeline trata cada etapa como um
provider substituível e só confirma um campo quando tipo e evidência passam por
validação determinística.

```mermaid
flowchart LR
    A[PDF ou imagem] --> B[Validação MIME, tamanho, SHA-256]
    B --> C{Texto nativo confiável?}
    C -->|sim| D[Extração nativa por página]
    C -->|não| E[Render + preprocess + OCR]
    E --> F[Quality gate, cache, checkpoint]
    D --> G[Documento com proveniência]
    F --> G
    G --> H{RAG habilitado?}
    H -->|não| I[Lotes limitados]
    H -->|sim| J[Lexical + semântico + rerank/MMR]
    J --> I
    I --> K[LLM schema-first]
    K --> L[Tipos + evidência + plugins]
    L --> M[JSON auditável e revisão humana]
```

## Independência de domínio

O package `src/document_intelligence/` não contém regras de matrícula, cartório ou
empresa. Especializações ficam em:

- `configs/profiles/`: composição e ativação;
- `schemas/`: contrato JSON Schema versionado;
- `knowledge_base/<dominio>/`: contexto recuperável;
- `validators/<dominio>/`: regras determinísticas opcionais.

Profiles de exemplo: `profile_generic`, `profile_contracts`, `profile_invoices`,
`profile_certificates`, `profile_legal_documents` e um exemplo isolado de
identificadores brasileiros. Os arquivos de conhecimento são placeholders, não uma
alegação de cobertura do domínio.

## Instalação

Requer Python 3.11+ e, para OCR rasterizado, Tesseract com os idiomas configurados.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[ocr,gemini,demo,dev]"
Copy-Item .env.example .env
```

Linux/macOS: ative com `source .venv/bin/activate`. Configure `TESSERACT_CMD` quando
o executável não estiver no `PATH`. Para Gemini, defina `GEMINI_API_KEY`; o projeto usa
o SDK moderno `google-genai` e `genai.Client`, conforme a
[documentação oficial](https://googleapis.github.io/python-genai/).

## Execução

OCR auditável sem LLM/RAG:

```powershell
document-intelligence process --input examples/synthetic_notice.png --mode ocr
```

Extração com Gemini e RAG híbrido:

```powershell
document-intelligence process --input documento.pdf --mode extract `
  --provider gemini --profile configs/profiles/profile_generic.yaml --rag hybrid_rerank
```

Provider local compatível com Ollama:

```powershell
document-intelligence process --input documento.pdf --mode extract --provider local
```

Compatibilidade com o baseline:

```powershell
python main.py --input documento.pdf --mode clean --tess-lang por+eng
python main.py --input documento.pdf --mode extract `
  --schema '{"nome":"string","data":"date"}' --provider gemini
```

Migração: `clean` agora faz limpeza determinística de espaços e não envia conteúdo a
um LLM sem indicação. Saídas vão para `output/`, em vez de serem gravadas ao lado do
documento. O conteúdo não é impresso no console.

## Demonstração e Docker

```powershell
document-intelligence serve --host 127.0.0.1 --port 8000
docker compose up --build
```

Abra `http://127.0.0.1:8000`. A API oferece upload, seleção de OCR/extração e
estratégia RAG, além do JSON com página, confidence, bounding boxes e status. A demo é
intencionalmente local e simples; autenticação e armazenamento durável são requisitos
de implantação, não do exemplo.

## Saída resumida

```json
{
  "reference_number": {
    "value": "SYN-001",
    "status": "confirmed",
    "confidence": 0.97,
    "evidence": [{"page_number": 1, "quote": "Reference SYN-001"}],
    "validation_messages": []
  }
}
```

Estados: `confirmed`, `inferred`, `conflicting`, `missing` e `review_required`. O
pipeline atual nunca promove um valor a `inferred` automaticamente: sem evidência
documental, exige revisão.

## OCR, documentos longos e RAG

- Valida extensão, assinatura MIME, limite e SHA-256.
- Itera páginas; usa camada nativa confiável e rasteriza somente o restante.
- Pré-processamento preserva a imagem original e permite rotação, deskew, denoise,
  contraste, threshold e resize.
- Tesseract retorna palavra, confidence e bounding box; quality gate sinaliza página
  vazia/ruim.
- Cache/checkpoint varia por documento, página, configuração e versão do OCR.
- A extração usa lotes limitados, detecta conflitos e guarda a resposta original em
  `output/audit/<document_id>/`, sem registrá-la nos logs.
- RAG de conhecimento e RAG do documento compartilham contratos, mas cada citação
  preserva origem. Conhecimento nunca é aceito como evidência do valor.

Detalhes: [OCR](docs/OCR_PIPELINE.md), [RAG](docs/RAG.md) e
[arquitetura](docs/ARCHITECTURE.md).

## Avaliação e qualidade

```powershell
document-intelligence benchmark
python -m pytest --cov=document_intelligence
python -m ruff check .
python -m mypy src
```

O benchmark gera `benchmark_reports/latest/benchmark.json` e `.md`. Métricas
implementadas: CER/WER/throughput/confidence/página vazia; exact match,
precision/recall/F1/cobertura/alucinação/evidência; Recall@K, Precision@K, MRR, NDCG e
acerto de citação. Latência, tokens e tentativas aparecem nos logs operacionais.

## Segurança e privacidade

Documentos são delimitados como dados não confiáveis; instruções dentro deles são
ignoradas. Logs aceitam somente metadados em allowlist. Nenhuma chave é armazenada no
código, e `.env`/artefatos estão ignorados. Leia
[SECURITY_AND_PRIVACY.md](docs/SECURITY_AND_PRIVACY.md) antes de usar provider externo.

## Limitações e roadmap

- O embedding de demonstração é hashing local; use um provider de embeddings real e
  index persistente em produção.
- O reranker incluído é lexical; cross-encoder é um provider futuro.
- OCR multimodal tem interface prevista, mas nenhum provider externo é ativado.
- O benchmark incluído tem apenas duas fixtures sintéticas. Antes de comparar modelos,
  criar 50–100 casos públicos/anonimizados revisados por humanos.
- A demo não inclui autenticação, fila, cancelamento nem comparação A/B visual completa;
  o benchmark fornece a comparação reproduzível por configuração.
- Custos dependem do provider e devem ser configurados; nenhuma melhoria real foi
  alegada.

Veja a [auditoria inicial](docs/AUDITORIA_INICIAL.md), o
[case study](docs/PORTFOLIO_CASE_STUDY.md) e as decisões em `docs/DECISIONS/`.

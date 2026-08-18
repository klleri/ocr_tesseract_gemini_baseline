# Auditoria técnica inicial

Data: 2026-08-17
Baseline: `klleri/ocr_tesseract_gemini_baseline`, branch `master`, conteúdo obtido do ZIP público (1 commit).

## Resumo executivo

O baseline é um script único de 232 linhas que executa `arquivo -> renderização ->
Tesseract -> Gemini -> sidecar`. Ele serve como prova de conceito, mas não possui os
limites, contratos, validações ou evidências necessários para uso auditável. O maior
risco funcional imediato é a incompatibilidade entre o SDK declarado e a API usada:
`requirements.txt` fixa `google-generativeai==0.8.3`, enquanto `main.py` importa
`from google import genai` e tenta usar a API do pacote moderno `google-genai`. Mesmo
com o pacote correto, o código usa `configure` e `GenerativeModel`, que pertencem ao
SDK legado, e portanto mistura as duas interfaces.

O novo núcleo será independente de domínio. Profiles, schemas, conhecimento e
validadores especializados serão carregados por configuração e viverão apenas em
`configs/profiles/`, `schemas/`, `knowledge_base/<dominio>/` e
`validators/<dominio>/`. Fixtures serão sintéticas, públicas ou anonimizadas.

## Arquitetura e fluxo atuais

```mermaid
flowchart LR
    A[CLI argparse] --> B{PDF?}
    B -->|sim| C[pypdfium2 renderiza todas as páginas]
    B -->|não| D[OpenCV lê imagem]
    C --> D
    D --> E[Tesseract PSM 6]
    E --> F[concatenação integral]
    F --> G{modo}
    G -->|clean| H[Gemini texto livre]
    G -->|extract| I[Gemini JSON]
    H --> J[sidecar e console]
    I --> J
```

- Toda a implementação está em `main.py`.
- PDFs são integralmente renderizados para PNGs temporários antes do primeiro OCR.
- Não há extração da camada textual nativa.
- O Tesseract usa somente escala de cinza e `--psm 6`; OEM, confiança e bounding
  boxes não são expostos.
- Todas as páginas são concatenadas sem marcadores explícitos.
- O texto completo é enviado em uma única chamada ao Gemini.
- A resposta é gravada ao lado do documento de origem e parcialmente ou
  integralmente impressa no console.

## Dependências declaradas

| Dependência | Versão declarada | Uso/observação |
|---|---:|---|
| pytesseract | 0.3.13 | OCR |
| Pillow | 10.4.0 | imagem/renderização |
| pdf2image | 1.17.0 | declarada, não usada |
| opencv-python | 4.10.0.84 | escala de cinza |
| numpy | 2.1.2 | transitiva/direta no OpenCV |
| scikit-image | 0.24.0 | declarada, não usada |
| google-generativeai | 0.8.3 | SDK legado, incompatível com o import |
| python-dotenv | 1.0.1 | declarada, não usada |
| tqdm / rich | 4.66.5 / 13.9.2 | declaradas, não usadas |
| pydantic | 2.9.2 | declarada, não usada |
| pypdf | 5.0.1 | declarada, não usada |
| pypdfium2 | ausente | importada e necessária para PDFs |

O SDK oficial moderno usa `google-genai`, `genai.Client()` e
`client.models.generate_content(...)`. A refatoração deve adotar uma única API e
encapsulá-la atrás de um provider.

## Bugs e inconsistências

1. SDK Gemini declarado e API importada são incompatíveis; a chamada mistura ainda
   os estilos moderno e legado.
2. `pypdfium2` é importado, mas não está em `requirements.txt`.
3. `env.example` define `GOOGLE_API_KEY`; o código lê `GEMINI_API_KEY`.
4. `.env` nunca é carregado, apesar de `python-dotenv` estar declarado.
5. `init_gemini()` é chamado duas vezes em `gemini_clean_text`.
6. A função diz aceitar imagem, mas não valida extensão nem MIME; qualquer arquivo é
   enviado ao OpenCV.
7. `read_pdf_as_images` mantém todas as imagens renderizadas e seus caminhos até o
   fim, ampliando uso de disco e memória e impedindo checkpoint por página.
8. Objetos de PDF/página/imagem e o `NamedTemporaryFile` não são fechados de forma
   explícita e portável.
9. A exclusão temporária ignora todas as exceções, ocultando vazamentos.
10. PDFs com texto nativo são rasterizados e sofrem perda de qualidade desnecessária.
11. Não há marcador de página; evidência e ordem não podem ser auditadas.
12. Falha do LLM pode produzir `{}` silencioso, indistinguível de documento sem dados.
13. A regex gulosa de “reparo” JSON pode capturar conteúdo indevido e não valida o
    schema.
14. A CLI documenta `main.py`, enquanto o cabeçalho do script cita outro nome.
15. `clean` significa chamada obrigatória ao LLM, embora o README sugira limpeza
    básica e o nome não revele custo ou envio externo.
16. Prompts são fixos para português, documentos brasileiros e certidões, violando a
    independência de domínio requerida.

## Segurança e privacidade

- O conteúdo do documento é interpolado junto às instruções sem delimitação e sem
  política explícita contra prompt injection.
- O JSON extraído completo e parte do texto limpo são impressos no console; ambos
  podem conter PII.
- Não há redaction, classificação de dados, consentimento de provider externo,
  retenção, política de logs ou IDs opacos.
- Não há limite de tamanho, timeout, retry limitado, tratamento de 429, circuit
  breaker ou orçamento de tokens/custo.
- Saídas ao lado da entrada podem sobrescrever artefatos anteriores.
- Chaves não estão hardcoded, mas a divergência de nomes incentiva configuração
  improvisada. Não há varredura de segredos no CI.
- O README sugere adicionar licença, mas o proprietário não autorizou uma. Nenhuma
  licença será adicionada.

## Limitações de OCR e documentos longos

- Sem deskew, detecção/correção de rotação, denoise, contraste configurável,
  binarização adaptativa ou resize.
- PSM fixo, sem OEM configurável, confiança por palavra, bounding boxes ou quality
  gate.
- Sem distinção entre página vazia, falha técnica e OCR de baixa qualidade.
- Sem cache, checkpoint, retomada, hash, proveniência ou fallback multimodal.
- O documento completo é materializado e concatenado; escala de memória, latência e
  contexto do LLM crescem linearmente.
- Uma única chamada pode exceder a janela, truncar saída, perder evidências ou
  misturar campos de páginas diferentes. Não há batching nem resolução de conflitos.

## Testes, métricas e observabilidade

Não existem testes, CI, benchmark, ground truth, logs estruturados, traces ou
métricas. Não é possível sustentar alegações de qualidade. O baseline também não
registra versão de prompt/schema, tokens, custo, retries, throughput ou cache.

## Dívida técnica e acoplamentos

- CLI, I/O, OCR, prompt, provider, parsing e persistência no mesmo módulo.
- Dependência direta em implementações concretas e estado global do Tesseract.
- Configuração dispersa entre argumentos, ambiente e strings hardcoded.
- Ausência de modelos de domínio neutros para página, trecho, evidência, resultado e
  status de revisão.
- Formato de saída sem versão impede migração segura.

## Plano incremental priorizado

1. Criar package instalável, configuração segura, models/Protocols, observabilidade e
   shim da CLI antiga.
2. Implementar ingestão validada e processamento página a página, preferindo texto
   nativo confiável e OCR apenas quando necessário.
3. Adicionar pré-processamento, Tesseract configurável, proveniência, quality gate,
   cache e checkpoint.
4. Encapsular LLM moderno/local, extração schema-first em lotes, evidências,
   validação, retries e proteção contra prompt injection.
5. Implementar RAG de conhecimento e de documento, com lexical, semântico, híbrido,
   MMR, filtros, reranking e modo `disabled`.
6. Criar benchmark reproduzível com fixtures sintéticas e métricas separadas.
7. Entregar API/demo, testes, CI, containers, documentação e case study.

## Critérios objetivos de aceite

- A CLI legada `python main.py --input ... --mode clean|extract` possui teste de
  compatibilidade e migração documentada.
- Ingestão rejeita extensão/MIME/tamanho inválidos e calcula SHA-256 em teste.
- Um teste multipágina demonstra iteração página a página e marcador/proveniência.
- Texto nativo confiável evita OCR; páginas sem texto usam OCR mockado.
- Cache varia por hash de documento, página, configuração e versão; checkpoint evita
  reprocessamento em teste.
- Todo campo extraído possui `status`, `confidence` e evidências de página/trecho, ou
  é marcado como ausente/revisão.
- Saída inválida/truncada do provider falha de modo explícito após retries limitados.
- RAG pode ser desligado e cada estratégia retorna citações/scores ou `no_evidence`.
- Benchmark em fixture sintética gera Markdown e JSON sem alegar resultado externo.
- Logs JSON contêm IDs/etapa/duração sem conteúdo integral nem credenciais.
- `pytest`, Ruff e checagem de tipos executam no CI; providers externos são mockados.
- Nenhum exemplo, screenshot ou dataset contém documento privado ou PII real.

## Resultado da etapa

Auditoria baseada na leitura integral dos cinco arquivos do baseline. Nenhum teste
existia para executar nesta etapa. A próxima etapa introduz os primeiros testes antes
de substituir o comportamento do script.

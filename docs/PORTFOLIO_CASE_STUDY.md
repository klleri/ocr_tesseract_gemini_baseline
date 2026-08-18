# Portfolio case study

## Situação inicial

Um script único rasterizava todo PDF, concatenava OCR e enviava tudo ao Gemini. SDK,
variável de chave e dependências eram inconsistentes; não havia testes, evidência,
métricas ou logs seguros.

## Decisões

Foi criado um package domain-neutral com providers, pages lazy, texto nativo seletivo,
cache/checkpoint, schema-first extraction, RAG desligável e validação grounded. SDK
legado foi trocado pelo `google-genai` coerente. Regras brasileiras pedidas pelo
briefing foram isoladas em plugin/profile, sem contaminar o núcleo.

Alternativas rejeitadas: LLM para limpeza simples; OCR obrigatório em PDF nativo;
regex que “conserta” fatos; conhecimento RAG como fonte de valor; embeddings ou
melhorias de qualidade sem benchmark.

## Experimentos e resultados

Os testes usam providers mockados e fixtures sintéticas. A primeira execução expôs um
bug no resumo de Recall@K com K diferente por caso; ele foi corrigido. O resultado
reproduzível final fica em `benchmark_reports/latest` e deve ser reportado somente como
fixture sintética. Nenhuma conclusão sobre documentos reais é feita.

## Limitações e próximos passos

O dataset é pequeno, embedding/reranker são baselines locais, fallback multimodal e
telemetria exportada ainda são interfaces. O próximo passo legítimo é criar 50–100
casos públicos/anonimizados com revisão humana e executar a matriz A/B antes de escolher
modelos ou declarar ganho.

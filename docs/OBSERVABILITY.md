# Observability

`OperationLogger` grava JSONL com allowlist: trace/document/page IDs, etapa, provider,
modelo, motivo, tentativa, duração, tokens, código HTTP, fallback, cache, categoria de
erro e status. Texto OCR, prompt completo, resposta e chave não são campos permitidos.

Respostas brutas necessárias à auditoria ficam separadas em
`output/audit/<document_id>/<sha256>.json`. Esse diretório deve receber controle de
acesso, criptografia e política de retenção em produção.

Prometheus/OpenTelemetry não são dependências do núcleo. Um exporter futuro deve
consumir os mesmos eventos e usar IDs, nunca conteúdo, como atributos.

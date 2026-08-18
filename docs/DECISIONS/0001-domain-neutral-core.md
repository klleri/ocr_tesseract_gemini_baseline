# ADR 0001: Domain-neutral core

Status: accepted.

Profiles compõem schemas, conhecimento e plugins externos. Regras específicas dentro
do package foram rejeitadas porque acoplariam o fluxo a um cliente/documento e
invalidariam comparações. O custo é configuração adicional, compensado por contratos e
testes de plugin.

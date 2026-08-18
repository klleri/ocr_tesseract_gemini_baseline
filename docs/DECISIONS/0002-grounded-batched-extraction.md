# ADR 0002: Grounded batched extraction

Status: accepted.

Enviar o OCR integral em uma chamada foi rejeitado por memória, custo, truncamento e
perda de proveniência. Lotes por página preservam marcadores; a consolidação sinaliza
valores divergentes. JSON Schema reduz falhas estruturais, mas confirmação exige citação
literal no OCR e validação determinística.

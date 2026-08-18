# Security and privacy

## Controles implementados

- assinatura MIME, extensão, tamanho e arquivo regular;
- chaves só por ambiente; `.env` ignorado;
- documento delimitado como dados não confiáveis e instrução explícita anti-injection;
- structured output, validação de tipo, evidência literal e falha em truncamento;
- retry limitado só para falhas transitórias;
- logs por allowlist sem conteúdo; outputs e cache ignorados pelo Git;
- fixtures sintéticas; nenhuma licença adicionada.

## Responsabilidade de implantação

Antes de enviar conteúdo a Gemini ou outro provider: obter base legal/consentimento,
classificar dados, configurar residência/retenção, restringir e rotacionar credenciais,
criptografar disco e transporte, autenticar a API, limitar taxa, fazer malware scan e
definir exclusão. Não exponha a demo diretamente à internet.

Prompt injection pode ser mitigada, não eliminada apenas por prompt. A confirmação
determinística da citação é a barreira final; valores sem suporte viram revisão.

# OCR pipeline

- A extensão precisa combinar com a assinatura MIME e o arquivo respeitar o limite.
- SHA-256 vira ID opaco e chave de conteúdo.
- Em PDF, `pypdf` tenta texto por página. Quantidade mínima e proporção alfanumérica
  controlam confiança; páginas restantes são renderizadas individualmente por
  `pypdfium2`.
- A imagem original não é alterada. Uma cópia recebe OSD de rotação (quando
  disponível), deskew limitado, median blur, CLAHE, threshold opcional e resize.
- `image_to_data` preserva confidence e bounding box de cada palavra.
- Quality gate considera caracteres, confidence, controles inválidos e página vazia.
- Chave de cache: SHA-256(documento + página + config + versão do engine).

PSM, OEM, idioma, DPI e thresholds vivem no YAML. Campos obrigatórios são avaliados na
extração, pois o núcleo OCR não conhece o schema de um domínio. Um fallback multimodal
deve implementar `OCREngine` e registrar `source=multimodal`; não é habilitado por
padrão devido a custo e privacidade.

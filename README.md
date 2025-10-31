
# OCR Tesseract + Gemini (Baseline)

Pipeline simples e produtivo para extrair texto de PDFs/imagens com **Tesseract OCR** e, opcionalmente, **organizar/estruturar** o conteúdo com um **LLM (Gemini)**.

> **Fluxo geral:** `PDF/Imagem → Tesseract → (opcional) Gemini → texto limpo (.txt) ou JSON de campos (.json)`

---

## 📦 Estrutura do projeto

```
ocr_tesseract_gemini_baseline/
├─ archives/                 # Exemplos/entradas para teste (ex: 'exempleInput.pdf')
├─ output/                   # Saídas geradas (texto limpo e/ou JSON)
└─ main.py                   # CLI principal do pipeline
```

---

## 🚀 Funcionalidades

- **Modo `clean`**: roda OCR (Tesseract) e aplica limpeza/organização básica do texto.
  - **Saída**: arquivo `NOMEARQUIVO__clean.txt` ao lado do PDF original *e/ou* em `./output/` (dependendo de como você parametrizar o caminho).
- **Modo `extract`**: roda OCR e envia o texto bruto para o Gemini extrair **campos estruturados** em JSON conforme um **schema** informado.
  - **Saída**: arquivo `NOMEARQUIVO__fields.json` com os campos extraídos.

> As mensagens do `main.py` também imprimem o resultado no console para inspeção rápida.

---

## 🔧 Requisitos

- **Python** 3.9+
- **Tesseract OCR** instalado
  - **Windows** (ex.): `C:\Program Files\Tesseract-OCR\tesseract.exe`
  - Após instalar, teste no terminal: `tesseract --version`
- (Opcional para `extract`) **Chave de API do Gemini**
  - Configure a variável de ambiente `GOOGLE_API_KEY` (ou equivalente conforme seu SDK).
- Bibliotecas Python (exemplo mínimo sugerido):
  - `pytesseract`, `Pillow`, `pdf2image` (para converter PDFs em imagens quando necessário),
  - `google-generativeai` (ou SDK que você estiver usando para o Gemini),
  - `tqdm`/`rich` (opcional, para barras de progresso), `argparse` (nativo), `json` (nativo).

> Se houver um `requirements.txt` próprio, priorize-o. Como este baseline é compacto, as dependências podem variar conforme sua versão do `main.py`.

---

## 🕹️ Uso — Linha de Comando

### 1) Texto limpo (modo `clean`)

```bash
python main.py   --input "C:/Users/SeuUsuario/Documents/ocr/guia.pdf"   --mode clean   --tess-lang por+eng   --tesseract-cmd "C:/Program Files/Tesseract-OCR/tesseract.exe"
```

**O que acontece:**  
- Executa OCR com o `tesseract` usando os idiomas fornecidos.  
- Faz limpeza/organização do texto em pt-BR.  
- Salva `guia__clean.txt` (além de imprimir no console).

---

### 2) Extração estruturada (modo `extract`)

```bash
python main.py   --input "C:/Users/SeuUsuario/Documents/ocr/guia.pdf"   --mode extract   --schema '{"nome":"string","data":"date","livro":"string","folha":"string"}'   --tess-lang por+eng   --tesseract-cmd "C:/Program Files/Tesseract-OCR/tesseract.exe"
```

**O que acontece:**  
- Executa OCR com o `tesseract`.  
- Envia o texto bruto ao **Gemini**, que retorna um **JSON** seguindo o schema fornecido.  
- Salva `guia__fields.json` (além de imprimir no console).

> **Dica:** O `schema` deve ser um JSON válido. Exemplo mínimo: `{"nome":"string","data":"date"}`.

---

## 🔑 Configuração da chave Gemini

Dependendo do SDK utilizado no `main.py`, as formas mais comuns são:

- Definir variável de ambiente antes de rodar:
  ```bash
  set GOOGLE_API_KEY=seu_token_aqui       # Windows (cmd)
  $env:GOOGLE_API_KEY="seu_token_aqui"    # Windows (PowerShell)
  export GOOGLE_API_KEY=seu_token_aqui     # Linux/macOS
  ```

- Ou carregar via arquivo `.env` com `python-dotenv` (se implementado).
- Ou passar por argumento `--model` (quando você alterna entre `gemini-1.5-pro`, `gemini-2.0-flash` etc.) caso seu `main.py` exponha essa flag.

---

## 📁 Entradas e Saídas

- **Entrada**: PDF ou imagem (PNG, JPG).  
  Coloque seus arquivos em `archives/` ou aponte `--input` diretamente para a pasta/arquivo.
- **Saídas**: por padrão são salvas ao lado do arquivo de origem e/ou em `./output/` (conforme a lógica do `main.py`).
  - `__clean.txt` → resultado do modo `clean`  
  - `__fields.json` → resultado do modo `extract`

> O nome do arquivo de saída reutiliza o nome-base do documento de entrada.

---

## 🧪 Exemplos rápidos

- **Usar o exemplo incluído**:
  ```bash
  python main.py --input "./archives/exempleInput.pdf" --mode clean --tess-lang por
  ```

- **Extração de campos** (schema simples):
  ```bash
  python main.py --input "./archives/exempleInput.pdf" --mode extract --schema '{"nome":"string","data":"date"}' --tess-lang por
  ```

---

## 🛠️ Notas técnicas (resumo)

- O `main.py` expõe uma **CLI** com flags como:
  - `--input` (arquivo ou pasta),  
  - `--mode {clean|extract}`,  
  - `--tess-lang` (ex.: `por+eng`),  
  - `--tesseract-cmd` (caminho do binário no Windows),  
  - possivelmente `--model` (nome do modelo Gemini), `--schema` (apenas para `extract`).  
- No modo `extract`, o script:
  1. roda OCR → texto bruto;
  2. envia ao Gemini com um prompt que **pede JSON** conforme `--schema`;
  3. salva e imprime o JSON estruturado.

> O próprio `main.py` avisa quando o `schema` está inválido e encerra com código de erro adequado.

---

## 🧰 Dicas de qualidade OCR

- **Idiomas**: use `--tess-lang por+eng` quando houver termos em inglês.  
- **Imagem ruim?** Pré-processamento ajuda: **deskew (desinclinar)**, **reduzir ruído sal-e-pimenta**, **binarização adaptativa**, **aumentar contraste**.  
- **PDF escaneado**: use `pdf2image`/`poppler` para gerar imagens (300–400 DPI) antes do OCR.
- **Páginas múltiplas**: agregue textos em ordem e sinalize quebras de página para o LLM entender contexto.

---

## 🧯 Solução de problemas

- **“tesseract: not found”** → garanta a instalação e a flag `--tesseract-cmd` (Windows) ou que o binário está no `PATH` (Linux/macOS).
- **Resultados ruins** → teste outra combinação em `--tess-lang` e melhore o pré-processamento.
- **Erro de schema** → confira se `--schema` é JSON válido (aspas duplas, sem vírgulas sobrando).
- **Quota/credenciais do Gemini** → verifique a variável `GOOGLE_API_KEY` e o plano da conta (mensagens de erro 401/429).

---

## 🗺️ Roadmap (sugestões)

- `requirements.txt` com versões fixadas.  
- Suporte a **pasta** em `--input` (varrer e processar em lote com barra de progresso).  
- Logs estruturados e **relatório CSV** (arquivo, páginas, tokens consumidos, tempo, status).  
- Modo **“only-ocr”** (sem LLM) e modo **“ocr+llm-postclean”** (LLM apenas para normalizar texto).  
- Testes unitários básicos (mock do LLM) e GH Actions.

---

## 📄 Licença

Defina a licença de sua preferência (por exemplo, MIT).

---

## 🙌 Créditos

- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract)
- [Gemini](https://ai.google.dev/)
- Comunidade de OCR/LLM que inspirou este baseline.

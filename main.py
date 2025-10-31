
## Pipeline: PDF/Imagem -> Tesseract -> Gemini
#
#  # 1) Limpar/organizar o texto em pt-BR
#  python ocr_tesseract_gemini.py --input "C:\Users\Documents\ocr\guia.pdf" --mode clean \
#      --tess-lang por+eng --tesseract-cmd "C:\Program Files\Tesseract-OCR\tesseract.exe"
#
#  # 2) Extrair campos como JSON 
#  python ocr_tesseract_gemini.py --input "C:\Users\Documents\ocr\guia.pdf" --mode extract \
#      --schema '{"nome":"string","data":"date","livro":"string","folha":"string"}' \
#      --tess-lang por+eng
#
#Saídas:
#  - Texto limpo impresso no console e salvo ao lado do arquivo como <nome>__clean.txt (modo clean)
#  - JSON impresso e salvo como <nome>__fields.json (modo extract)


from __future__ import annotations

import os, sys, json, argparse, tempfile, shutil
from pathlib import Path
import cv2
import pytesseract
from PIL import Image
import pypdfium2
from google import genai


os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
os.environ.setdefault("OMP_NUM_THREADS", "1")


def read_pdf_as_images(pdf_path: str, dpi: int = 300) -> list[str]:
    """ Transforma o PDF como PNG temporário """
    images = []
    pdf = pypdfium2.PdfDocument(pdf_path)
    for i in range(len(pdf)):
        page = pdf[i]
        pil = page.render(scale=dpi/72).to_pil()
        tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        pil.save(tmp.name)
        images.append(tmp.name)
    return images


def ocr_tesseract_image(img_path: str, lang: str, tesseract_cmd: str | None) -> str:
    """ Executa OCR Tesseract"""
    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
    elif shutil.which("tesseract") is None:
        raise RuntimeError("tesseract.exe não encontrado no PATH")

    im = cv2.imread(img_path)
    if im is None:
        raise RuntimeError(f"OpenCV não conseguiu abrir a imagem: {img_path}")
    gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    txt = pytesseract.image_to_string(gray, lang=lang, config="--psm 6")
    return txt


def run_ocr_any(path: str, lang: str, tesseract_cmd: str | None) -> str:
    """Aceita PDF/IMG; Cso seja PDF, renderiza páginas e concatena o resultado de toda no mesmo arquivo"""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(path)
    if p.suffix.lower() == ".pdf":
        imgs = read_pdf_as_images(str(p))
        try:
            parts = [ocr_tesseract_image(ip, lang, tesseract_cmd) for ip in imgs]
            return "\n\n".join(parts)
        finally:
            for ip in imgs:
                try:
                    os.remove(ip)
                except Exception:
                    pass
    else:
        return ocr_tesseract_image(str(p), lang, tesseract_cmd)

def save_sidecar(base: Path, suffix: str, content: str):
    """Salva arquivo """
    out = base.parent / f"{base.stem}{suffix}"
    out.write_text(content, encoding="utf-8")
    return out



#   Prompts
SYSTEM_CLEAN = (
    "Você é um assistente especializado em normalização de textos OCR de documentos brasileiros (certidões, ofícios, guias). "
    "Sua tarefa é: 1) corrigir erros comuns de OCR (acentos, caracteres trocados, quebras erradas), "
    "2) remover artefatos (marcas d'água, cabeçalhos/rodapés repetidos), 3) preservar o sentido original em português, "
    "4) reorganizar parágrafos seguindo a leitura natural (esquerda→direita, cima→baixo), "
    "5) manter FIELMENTE nomes, números, datas e códigos. "
    "Não invente conteúdo. Se algo estiver ilegível, sinalize com '[ilegível]'."
)

USER_INSTR_CLEAN = (
    "Limpe e organize o texto OCR abaixo, corrija prováveis erros de tradução/dígitos/letras (por↔ing), "
    "restaure acentos e normalize a pontuação. Retorne apenas o texto final em pt-BR, sem comentários."
)

SYSTEM_EXTRACT = (
    "Você é um assistente para EXTRAÇÃO ESTRUTURADA de campos a partir de texto OCR de documentos brasileiros (certidões). "
    "Extraia apenas o que você conseguir com ALTA confiança, não invente. "
    "Use os tipos indicados no schema: 'string', 'date' (formato ISO YYYY-MM-DD), 'number'. "
    "Se o valor for ausente, use null."
)

USER_INSTR_EXTRACT = (
    "Com base no texto OCR a seguir, extraia os campos definidos no schema fornecido e retorne em JSON válido."
)

def init_gemini():
    """ API Gemini """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise EnvironmentError("Defina uma key para a API do Gemini")
    genai.configure(api_key=api_key)

def gemini_clean_text(raw_text: str, model_name: str = "gemini-2.5-flash") -> str:
    """
    Gemini trabalha no RAW text e retorna melhoria/ajustes
    """
    init_gemini()
    init_gemini()
    model = genai.GenerativeModel(model_name)
    # Instruções + conteúdo OCR
    resp = model.generate_content(
        [
            {"role": "system", "parts": [SYSTEM_CLEAN]},
            {"role": "user", "parts": [USER_INSTR_CLEAN, "\n TEXTO OCR n", raw_text]},
        ],
        
        generation_config={"temperature": 0.2}
    )
    return resp.text or ""


def gemini_extract_fields(raw_text: str, schema: dict, model_name: str = "gemini-2.5-flash") -> dict:
    """
    Pede ao Gemini para extrair campos conforme SHEMA e retornar JSON válido
    """
    init_gemini()
    model = genai.GenerativeModel(model_name)
    generation_config = {
        "temperature": 0.0,
        "response_mime_type": "application/json",
        
    }

    prompt = {
        "schema_hint": schema,
        "instructions": USER_INSTR_EXTRACT,
        "text_ocr": raw_text,
    }

    resp = model.generate_content(
        [
            {"role": "system", "parts": [SYSTEM_EXTRACT]},
            {"role": "user", "parts": [json.dumps(prompt, ensure_ascii=False)]},
        ],
        generation_config=generation_config
    )


    try:
        return json.loads(resp.text)
    except Exception:
        import re
        m = re.search(r"\{.*\}", resp.text, flags=re.S)
        if m:
            return json.loads(m.group(0))
        return {}


#  CLI e execução 
def parse_args():
    p = argparse.ArgumentParser(description="OCR")
    p.add_argument("--input", "-i", required=True, help="Caminho do PDF/Imagem.")
    p.add_argument("--tess-lang", default="por+eng", help="Idioma (eng, por...).")
    p.add_argument("--tesseract-cmd", default=None, help="Caminho completo do tesseract.exe.")
    p.add_argument("--mode", choices=["clean", "extract"], default="clean",
                   help="clean = retornar texto limpo; extract = retornar JSON de campos.")
    p.add_argument("--schema", default=None,
                   help="Schema JSON para extração (ex.: '{\"nome\":\"string\",\"data_nascimento\":\"date\"}').")
    p.add_argument("--model", default="gemini-2.5-flash", help="Modelo Gemini.")
    return p.parse_args()

def main():
    args = parse_args()
    src = Path(args.input)
    if not src.exists():
        print(f"Arquivo não encontrado: {src}")
        sys.exit(1)

    # 1) OCR
    print("[INFO] Rodando OCR...")
    raw_text = run_ocr_any(str(src), args.tess_lang, args.tesseract_cmd)

    if args.mode == "clean":
        # 2a) Limpeza/organização com Gemini
        print("[INFO] Rodando Gemini...")
        cleaned = gemini_clean_text(raw_text, model_name=args.model)
        out_path = save_sidecar(src, "__clean.txt", cleaned)
        print("\n TEXTO LIMPO \n")
        print(cleaned[:2000] + ("\n...\n" if len(cleaned) > 2000 else ""))
        print(f"\n[OK] Texto completo salvo em: {out_path}")

    else:
        # 2b) Extração de campos em JSON
        if not args.schema:
            print("[ERRO] --mode extract requer --schema (JSON com tipos).")
            sys.exit(2)
        try:
            schema = json.loads(args.schema)
        except Exception as e:
            print("[ERRO] Schema inválido. Passe um JSON. Ex.: '{\"nome\":\"string\",\"data\":\"date\"}'")
            sys.exit(3)

        print("[INFO] Enviando ao Gemini para extração estruturada...")
        data = gemini_extract_fields(raw_text, schema=schema, model_name=args.model)
        out_path = save_sidecar(src, "__fields.json", json.dumps(data, ensure_ascii=False, indent=2))
        print("\n===== CAMPOS EXTRAÍDOS (JSON) =====\n")
        print(json.dumps(data, ensure_ascii=False, indent=2))
        print(f"\n[OK] JSON salvo em: {out_path}")


if __name__ == "__main__":
    main()

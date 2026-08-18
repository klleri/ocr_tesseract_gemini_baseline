"""Minimal FastAPI demonstration with auditable JSON export."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Annotated, Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse

from document_intelligence.config import AppConfig
from document_intelligence.pipeline import DocumentPipeline

app = FastAPI(title="Document Intelligence Pipeline", version="0.1.0")


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return "\n".join(
        [
            "<!doctype html><html><head><title>Document Intelligence Pipeline</title>",
            "<style>body{font:16px system-ui;max-width:900px;margin:40px auto}",
            "pre{background:#111;color:#eee;padding:16px;overflow:auto}</style></head>",
            "<body><h1>Document Intelligence Pipeline</h1>",
            "<p>Use synthetic, public or anonymized files only.</p>",
            "<form id=f><input type=file name=file required>",
            "<select name=mode><option>ocr</option><option>extract</option></select>",
            "<select name=rag><option>off</option><option>lexical</option>",
            "<option>semantic</option><option>hybrid</option>",
            "<option>hybrid_rerank</option></select><button>Process</button></form>",
            "<pre id=o>Ready.</pre><script>f.onsubmit=async e=>{e.preventDefault();",
            "o.textContent='Processing page by page...';",
            "let r=await fetch('/api/process',{method:'POST',body:new FormData(f)});",
            "o.textContent=JSON.stringify(await r.json(),null,2)}</script></body></html>",
        ]
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/process")
async def process(
    file: Annotated[UploadFile, File()],
    mode: Annotated[str, Form()] = "ocr",
    rag: Annotated[str, Form()] = "off",
) -> dict[str, Any]:
    if mode not in {"ocr", "extract"}:
        raise HTTPException(400, "mode must be ocr or extract")
    if rag not in {"off", "lexical", "semantic", "hybrid", "hybrid_rerank"}:
        raise HTTPException(400, "unsupported RAG strategy")
    suffix = Path(file.filename or "upload").suffix
    with tempfile.TemporaryDirectory(prefix="document-intelligence-") as temporary:
        path = Path(temporary) / f"upload{suffix}"
        size = 0
        with path.open("wb") as stream:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > 50 * 1024 * 1024:
                    raise HTTPException(413, "upload exceeds 50 MiB")
                stream.write(chunk)
        config = AppConfig.load()
        config = config.model_copy(
            update={
                "rag": config.rag.model_copy(
                    update={"enabled": rag != "off", **({"strategy": rag} if rag != "off" else {})}
                )
            }
        )
        pipeline = DocumentPipeline(config)
        try:
            document = pipeline.process_ocr(path)
            extraction = pipeline.extract(document) if mode == "extract" else None
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(422, str(exc)) from exc
        return {
            "source_layers": [
                "native_text_or_ocr",
                "llm" if extraction else None,
                "validation",
                "rag" if rag != "off" else None,
            ],
            "ocr": document.model_dump(mode="json"),
            "extraction": extraction.model_dump(mode="json") if extraction else None,
        }

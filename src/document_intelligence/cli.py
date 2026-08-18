"""CLI with compatibility for the baseline flags and new benchmark/serve commands."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from document_intelligence.config import AppConfig
from document_intelligence.evaluation.runner import run_benchmark
from document_intelligence.pipeline import DocumentPipeline


def _schema_argument(value: str | None, fallback: Path) -> dict[str, Any] | Path:
    if not value:
        return fallback
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        path = Path(value)
        if not path.exists():
            raise ValueError("--schema must be valid JSON or an existing JSON file") from None
        return path
    if not isinstance(parsed, dict):
        raise ValueError("--schema JSON must be an object")
    # Backward-compatible {field: type} is converted to JSON Schema.
    if parsed.get("type") != "object" or "properties" not in parsed:
        properties = {
            name: {
                "type": [
                    kind if kind in {"string", "number", "integer", "boolean"} else "string",
                    "null",
                ]
            }
            for name, kind in parsed.items()
        }
        return {"$id": "cli-inline/1.0", "type": "object", "properties": properties}
    return parsed


def _process_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Auditable document intelligence pipeline")
    parser.add_argument("--input", "-i", required=True, help="PDF or image path")
    parser.add_argument("--mode", choices=["ocr", "clean", "extract"], default="clean")
    parser.add_argument("--profile", default=None, help="YAML profile path")
    parser.add_argument("--schema", default=None, help="JSON Schema file or legacy inline JSON")
    parser.add_argument("--tess-lang", default=None, help="Tesseract language(s)")
    parser.add_argument("--tesseract-cmd", default=None, help="Tesseract executable path")
    parser.add_argument("--model", default=None, help="LLM model override")
    parser.add_argument("--provider", choices=["gemini", "local", "disabled"], default=None)
    parser.add_argument(
        "--rag", choices=["off", "lexical", "semantic", "hybrid", "hybrid_rerank"], default=None
    )
    parser.add_argument("--output-dir", default=None)
    return parser


def _run_process(arguments: list[str]) -> int:
    args = _process_parser().parse_args(arguments)
    config = AppConfig.load(args.profile)
    ocr_updates: dict[str, Any] = {}
    if args.tess_lang:
        ocr_updates["language"] = args.tess_lang
    if args.tesseract_cmd:
        ocr_updates["tesseract_cmd"] = args.tesseract_cmd
    llm_updates: dict[str, Any] = {}
    if args.model:
        llm_updates["model"] = args.model
    if args.provider:
        llm_updates["provider"] = args.provider
    elif args.mode == "extract" and config.llm.provider == "disabled":
        llm_updates["provider"] = "gemini"
    rag_updates: dict[str, Any] = {}
    if args.rag:
        rag_updates["enabled"] = args.rag != "off"
        if args.rag != "off":
            rag_updates["strategy"] = args.rag
    config = config.model_copy(
        update={
            "ocr": config.ocr.model_copy(update=ocr_updates),
            "llm": config.llm.model_copy(update=llm_updates),
            "rag": config.rag.model_copy(update=rag_updates),
            "output_dir": Path(args.output_dir) if args.output_dir else config.output_dir,
        }
    )
    pipeline = DocumentPipeline(config)
    source = Path(args.input)
    document = pipeline.process_ocr(source)
    extraction = None
    if args.mode == "extract":
        try:
            schema = _schema_argument(args.schema, config.schema_path)
        except ValueError as exc:
            _process_parser().error(str(exc))
        extraction = pipeline.extract(document, schema)
    outputs = pipeline.write_outputs(source, document, extraction)
    if args.mode == "clean":
        # Deterministic cleanup avoids an unnecessary provider call and preserves facts.
        cleaned = re.sub(r"[ \t]+", " ", document.marked_text)
        clean_path = config.output_dir / f"{source.stem}__clean.txt"
        clean_path.write_text(cleaned, encoding="utf-8")
        outputs.append(clean_path)
    print(json.dumps({"document_id": document.document_id, "outputs": [str(p) for p in outputs]}))
    return 0


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments and arguments[0] == "process":
        arguments.pop(0)
    if arguments and arguments[0] == "benchmark":
        parser = argparse.ArgumentParser(description="Run the reproducible synthetic benchmark")
        parser.add_argument("--dataset", default="evaluation/datasets/synthetic_v1/cases.json")
        parser.add_argument("--output", default="benchmark_reports/latest")
        args = parser.parse_args(arguments[1:])
        report = run_benchmark(args.dataset, args.output)
        print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
        return 0
    if arguments and arguments[0] == "serve":
        parser = argparse.ArgumentParser(description="Serve the FastAPI demonstration")
        parser.add_argument("--host", default="127.0.0.1")
        parser.add_argument("--port", type=int, default=8000)
        args = parser.parse_args(arguments[1:])
        try:
            import uvicorn
        except ImportError:
            print("Install the 'demo' extra to serve the API", file=sys.stderr)
            return 2
        uvicorn.run("document_intelligence.api:app", host=args.host, port=args.port)
        return 0
    return _run_process(arguments)


if __name__ == "__main__":
    raise SystemExit(main())

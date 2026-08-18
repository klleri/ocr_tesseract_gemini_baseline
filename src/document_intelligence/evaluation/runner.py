"""Benchmark runner over explicitly synthetic fixture cases."""

from __future__ import annotations

import json
from pathlib import Path
from statistics import mean
from typing import Any

from document_intelligence.evaluation.metrics import extraction_metrics, ocr_metrics, rag_metrics
from document_intelligence.models import Chunk
from document_intelligence.rag import (
    HashingEmbedder,
    HybridRetriever,
    LexicalRetriever,
    SemanticRetriever,
)


def _rag_ab_case(case: dict[str, Any]) -> dict[str, dict[str, float]]:
    chunks = [
        Chunk(chunk_id=chunk_id, text=text, document_id=case["id"])
        for chunk_id, text in case["retrieval_corpus"].items()
    ]
    lexical = LexicalRetriever(chunks)
    semantic = SemanticRetriever(chunks, HashingEmbedder(64))
    hybrid = HybridRetriever(lexical, semantic)
    k = case.get("k", 3)
    query = case["query"]
    ranked = {
        "lexical": lexical.search(query, top_k=k),
        "semantic": semantic.search(query, top_k=k),
        "hybrid": hybrid.search(query, top_k=k, min_score=0),
        "hybrid_rerank": hybrid.search(query, top_k=k, min_score=0, rerank=True),
    }
    expected = set(case["expected_chunks"])
    return {
        strategy: rag_metrics(expected, [item.chunk.chunk_id for item in result.chunks], k)
        for strategy, result in ranked.items()
    }


def _mean_at_k(cases: list[dict[str, float]], prefix: str) -> float:
    return mean(
        next(value for key, value in case.items() if key.startswith(prefix)) for case in cases
    )


def run_benchmark(dataset_path: str | Path, output_dir: str | Path) -> dict[str, Any]:
    dataset = json.loads(Path(dataset_path).read_text(encoding="utf-8"))
    if dataset.get("data_classification") != "synthetic":
        raise ValueError("Bundled benchmark accepts only datasets explicitly marked synthetic")
    case_results: list[dict[str, Any]] = []
    for case in dataset["cases"]:
        case_results.append(
            {
                "id": case["id"],
                "ocr": ocr_metrics(case["ocr_reference"], case["ocr_prediction"]),
                "extraction": extraction_metrics(
                    case["expected_fields"],
                    case["predicted_fields"],
                    case["evidence_present"],
                ),
                "rag": rag_metrics(
                    set(case["expected_chunks"]), case["ranked_chunks"], case.get("k", 3)
                ),
                "rag_ab": _rag_ab_case(case),
            }
        )
    summary = {
        "dataset": dataset["name"],
        "data_classification": "synthetic",
        "case_count": len(case_results),
        "ocr": {
            metric: mean(case["ocr"][metric] for case in case_results)
            for metric in ("cer", "wer", "empty_page_rate")
        },
        "extraction": {
            metric: mean(case["extraction"][metric] for case in case_results)
            for metric in ("exact_match", "precision", "recall", "f1", "hallucination_rate")
        },
        "rag": {
            "recall_at_k": mean(
                next(value for key, value in case["rag"].items() if key.startswith("recall@"))
                for case in case_results
            ),
            "precision_at_k": mean(
                next(value for key, value in case["rag"].items() if key.startswith("precision@"))
                for case in case_results
            ),
            "mrr": mean(case["rag"]["mrr"] for case in case_results),
            "ndcg": mean(case["rag"]["ndcg"] for case in case_results),
            "citation_hit": mean(case["rag"]["citation_hit"] for case in case_results),
        },
        "rag_ab": {
            strategy: {
                "recall_at_k": _mean_at_k(
                    [case["rag_ab"][strategy] for case in case_results], "recall@"
                ),
                "precision_at_k": _mean_at_k(
                    [case["rag_ab"][strategy] for case in case_results], "precision@"
                ),
                "mrr": mean(case["rag_ab"][strategy]["mrr"] for case in case_results),
                "ndcg": mean(case["rag_ab"][strategy]["ndcg"] for case in case_results),
            }
            for strategy in ("lexical", "semantic", "hybrid", "hybrid_rerank")
        },
    }
    report = {"summary": summary, "cases": case_results}
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "benchmark.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    markdown = [
        "# Synthetic benchmark report",
        "",
        "> These numbers describe bundled synthetic fixtures only; they are not a claim "
        "about real documents.",
        "",
        f"- Dataset: `{summary['dataset']}`",
        f"- Cases: {summary['case_count']}",
        f"- OCR CER: {summary['ocr']['cer']:.4f}",
        f"- OCR WER: {summary['ocr']['wer']:.4f}",
        f"- Extraction F1: {summary['extraction']['f1']:.4f}",
        f"- Extraction hallucination rate: {summary['extraction']['hallucination_rate']:.4f}",
        f"- RAG MRR: {summary['rag']['mrr']:.4f}",
        f"- RAG NDCG: {summary['rag']['ndcg']:.4f}",
        "",
        "## Retrieval A/B (synthetic corpus)",
        "",
        "| strategy | Recall@K | Precision@K | MRR | NDCG |",
        "|---|---:|---:|---:|---:|",
    ]
    markdown.extend(
        "| {strategy} | {recall_at_k:.4f} | {precision_at_k:.4f} | {mrr:.4f} | {ndcg:.4f} |".format(
            strategy=strategy, **metrics
        )
        for strategy, metrics in summary["rag_ab"].items()
    )
    (destination / "benchmark.md").write_text("\n".join(markdown) + "\n", encoding="utf-8")
    return report

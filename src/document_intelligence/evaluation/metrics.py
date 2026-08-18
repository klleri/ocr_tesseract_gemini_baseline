"""Dependency-free reproducible OCR, extraction and retrieval metrics."""

from __future__ import annotations

import math
import re
import unicodedata
from typing import Any


def _levenshtein(reference: list[str], prediction: list[str]) -> int:
    previous = list(range(len(prediction) + 1))
    for row, reference_item in enumerate(reference, 1):
        current = [row]
        for column, prediction_item in enumerate(prediction, 1):
            current.append(
                min(
                    current[-1] + 1,
                    previous[column] + 1,
                    previous[column - 1] + (reference_item != prediction_item),
                )
            )
        previous = current
    return previous[-1]


def normalize(value: Any) -> str:
    text = unicodedata.normalize("NFKC", str(value or "")).casefold()
    return re.sub(r"\s+", " ", text).strip()


def ocr_metrics(
    reference: str,
    prediction: str,
    *,
    duration_seconds: float = 0,
    pages: int = 1,
    confidences: list[float] | None = None,
) -> dict[str, float]:
    ref_chars, pred_chars = list(reference), list(prediction)
    ref_words, pred_words = reference.split(), prediction.split()
    return {
        "cer": _levenshtein(ref_chars, pred_chars) / max(len(ref_chars), 1),
        "wer": _levenshtein(ref_words, pred_words) / max(len(ref_words), 1),
        "characters_per_second": len(prediction) / duration_seconds if duration_seconds else 0,
        "pages_per_minute": pages * 60 / duration_seconds if duration_seconds else 0,
        "mean_confidence": sum(confidences or []) / max(len(confidences or []), 1),
        "empty_page_rate": 1.0 if not prediction.strip() else 0.0,
    }


def extraction_metrics(
    expected: dict[str, Any],
    predicted: dict[str, Any],
    evidence_present: dict[str, bool] | None = None,
) -> dict[str, Any]:
    fields = sorted(set(expected) | set(predicted))
    per_field: dict[str, dict[str, float]] = {}
    tp = fp = fn = exact = unsupported = 0
    for field in fields:
        wanted, got = expected.get(field), predicted.get(field)
        match = normalize(wanted) == normalize(got)
        if match:
            exact += 1
        if got is not None and wanted is not None and match:
            field_tp, field_fp, field_fn = 1, 0, 0
        elif got is not None:
            field_tp, field_fp, field_fn = 0, 1, int(wanted is not None)
        else:
            field_tp, field_fp, field_fn = 0, 0, int(wanted is not None)
        tp += field_tp
        fp += field_fp
        fn += field_fn
        precision = field_tp / max(field_tp + field_fp, 1)
        recall = field_tp / max(field_tp + field_fn, 1)
        per_field[field] = {
            "exact_match": float(match),
            "precision": precision,
            "recall": recall,
            "f1": 2 * precision * recall / max(precision + recall, 1e-12),
        }
        if (
            got is not None
            and evidence_present is not None
            and not evidence_present.get(field, False)
        ):
            unsupported += 1
    precision = tp / max(tp + fp, 1)
    recall = tp / max(tp + fn, 1)
    return {
        "exact_match": exact / max(len(fields), 1),
        "precision": precision,
        "recall": recall,
        "f1": 2 * precision * recall / max(precision + recall, 1e-12),
        "coverage": sum(value is not None for value in predicted.values()) / max(len(fields), 1),
        "unsupported_field_rate": unsupported
        / max(sum(v is not None for v in predicted.values()), 1),
        "hallucination_rate": fp / max(sum(v is not None for v in predicted.values()), 1),
        "per_field": per_field,
    }


def rag_metrics(expected_ids: set[str], ranked_ids: list[str], k: int) -> dict[str, float]:
    selected = ranked_ids[:k]
    hits = [1 if item in expected_ids else 0 for item in selected]
    reciprocal_rank = next((1 / rank for rank, hit in enumerate(hits, 1) if hit), 0)
    dcg = sum(hit / math.log2(rank + 1) for rank, hit in enumerate(hits, 1))
    ideal_hits = [1] * min(len(expected_ids), k)
    ideal_dcg = sum(hit / math.log2(rank + 1) for rank, hit in enumerate(ideal_hits, 1))
    return {
        f"recall@{k}": sum(hits) / max(len(expected_ids), 1),
        f"precision@{k}": sum(hits) / max(len(selected), 1),
        "mrr": reciprocal_rank,
        "ndcg": dcg / max(ideal_dcg, 1e-12),
        "citation_hit": float(bool(expected_ids & set(selected))),
    }

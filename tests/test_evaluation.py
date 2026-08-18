from document_intelligence.evaluation.metrics import extraction_metrics, ocr_metrics, rag_metrics
from document_intelligence.evaluation.runner import run_benchmark


def test_metrics_have_expected_bounds():
    assert ocr_metrics("abc", "abc")["cer"] == 0
    assert extraction_metrics({"a": "x"}, {"a": "x"})["f1"] == 1
    result = rag_metrics({"expected"}, ["noise", "expected"], 2)
    assert result["recall@2"] == 1
    assert result["mrr"] == 0.5


def test_benchmark_writes_json_and_markdown(tmp_path):
    report = run_benchmark("evaluation/datasets/synthetic_v1/cases.json", tmp_path)

    assert report["summary"]["data_classification"] == "synthetic"
    assert (tmp_path / "benchmark.json").exists()
    assert "not a claim about real documents" in (tmp_path / "benchmark.md").read_text()

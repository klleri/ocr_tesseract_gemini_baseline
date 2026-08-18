param(
    [string]$Dataset = "evaluation/datasets/synthetic_v1/cases.json",
    [string]$Output = "benchmark_reports/latest"
)

python -m document_intelligence.cli benchmark --dataset $Dataset --output $Output

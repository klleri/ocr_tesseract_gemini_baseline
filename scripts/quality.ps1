$ErrorActionPreference = "Stop"

python -m ruff check .
python -m mypy src
python -m pytest --cov=document_intelligence --cov-report=term-missing
python -m document_intelligence.cli benchmark

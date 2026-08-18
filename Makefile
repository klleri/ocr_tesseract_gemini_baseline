.PHONY: install test lint typecheck benchmark serve quality

install:
	python -m pip install -e ".[ocr,gemini,demo,dev]"

test:
	python -m pytest --cov=document_intelligence --cov-report=term-missing

lint:
	python -m ruff check .

typecheck:
	python -m mypy src

benchmark:
	python -m document_intelligence.cli benchmark

serve:
	python -m document_intelligence.cli serve

quality: lint typecheck test benchmark

import json

from document_intelligence.observability import OperationLogger


def test_logger_allows_metadata_but_drops_document_content(tmp_path):
    path = tmp_path / "operations.jsonl"
    logger = OperationLogger(path, level="CRITICAL")

    logger.emit(stage="ocr", document_id="opaque-id", raw_text="private content", status="ok")
    event = json.loads(path.read_text())

    assert event["document_id"] == "opaque-id"
    assert "raw_text" not in event
    assert "private content" not in path.read_text()

from __future__ import annotations

import hashlib

import pytest

from document_intelligence.config import IngestionConfig
from document_intelligence.ingestion import validate_document


def test_validate_document_checks_mime_size_and_hash(tmp_path):
    path = tmp_path / "synthetic.png"
    content = b"\x89PNG\r\n\x1a\n" + b"synthetic fixture"
    path.write_bytes(content)

    result = validate_document(path, IngestionConfig())

    assert result.mime_type == "image/png"
    assert result.sha256 == hashlib.sha256(content).hexdigest()
    assert result.document_id == result.sha256[:16]


def test_validate_document_rejects_extension_mime_mismatch(tmp_path):
    path = tmp_path / "synthetic.pdf"
    path.write_bytes(b"\x89PNG\r\n\x1a\nnot a pdf")

    with pytest.raises(ValueError, match="MIME mismatch"):
        validate_document(path, IngestionConfig())


def test_validate_document_rejects_unsupported_extension(tmp_path):
    path = tmp_path / "payload.exe"
    path.write_bytes(b"MZsynthetic")

    with pytest.raises(ValueError, match="Unsupported extension"):
        validate_document(path, IngestionConfig())

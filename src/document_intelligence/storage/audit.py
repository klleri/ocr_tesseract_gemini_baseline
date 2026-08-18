"""Local audit storage. Raw responses are never sent to application logs."""

from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path


class AuditStore:
    def __init__(self, root: Path) -> None:
        self.root = root

    def put_raw_response(self, document_id: str, content: str) -> str:
        digest = hashlib.sha256(content.encode()).hexdigest()
        target_dir = self.root / "audit" / document_id
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / f"{digest}.json"
        descriptor, temporary = tempfile.mkstemp(dir=target_dir, suffix=".tmp")
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                stream.write(content)
            os.replace(temporary, target)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
        return digest

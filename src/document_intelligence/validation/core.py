"""Domain-neutral deterministic type and grounded-evidence validation."""

from __future__ import annotations

import datetime as dt
import decimal
import re
import unicodedata
from typing import Any

from document_intelligence.models import Evidence, OCRDocument


def _normalize(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", text).casefold()
    return re.sub(r"\s+", " ", normalized).strip()


def verify_evidence(evidence: Evidence, document: OCRDocument) -> bool:
    page = next((item for item in document.pages if item.page_number == evidence.page_number), None)
    return bool(page and _normalize(evidence.quote) in _normalize(page.text))


def validate_extracted_value(value: Any, schema: dict[str, Any]) -> tuple[bool, str | None]:
    allowed = schema.get("type", "string")
    allowed_types = {allowed} if isinstance(allowed, str) else set(allowed)
    if value is None:
        return ("null" in allowed_types, None if "null" in allowed_types else "null_not_allowed")
    if "string" in allowed_types and isinstance(value, str):
        if schema.get("format") == "date":
            try:
                dt.date.fromisoformat(value)
            except ValueError:
                return False, "invalid_or_impossible_date"
        if (pattern := schema.get("pattern")) and re.fullmatch(pattern, value) is None:
            return False, "pattern_mismatch"
        return True, None
    if "number" in allowed_types and isinstance(value, int | float | decimal.Decimal):
        return True, None
    if "integer" in allowed_types and isinstance(value, int) and not isinstance(value, bool):
        return True, None
    if "boolean" in allowed_types and isinstance(value, bool):
        return True, None
    if "array" in allowed_types and isinstance(value, list):
        return True, None
    if "object" in allowed_types and isinstance(value, dict):
        return True, None
    return False, "type_mismatch"

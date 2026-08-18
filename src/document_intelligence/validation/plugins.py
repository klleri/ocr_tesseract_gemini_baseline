"""Load trusted validator plugins explicitly listed by a selected profile."""

from __future__ import annotations

import importlib
from typing import Any


def run_configured_validators(
    module_names: tuple[str, ...],
    field_name: str,
    value: Any,
    all_values: dict[str, Any],
) -> tuple[str, ...]:
    messages: list[str] = []
    for module_name in module_names:
        if not module_name.startswith("validators."):
            raise ValueError("Validator modules must live under validators/")
        module = importlib.import_module(module_name)
        validate = getattr(module, "validate", None)
        if not callable(validate):
            raise TypeError(f"Validator module {module_name} must expose validate()")
        result = validate(field_name, value, all_values)
        if not isinstance(result, list) or not all(isinstance(item, str) for item in result):
            raise TypeError(f"Validator module {module_name} returned an invalid contract")
        messages.extend(result)
    return tuple(messages)

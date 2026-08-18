"""Profile-loadable adapter for optional Brazilian identifier rules."""

from __future__ import annotations

from typing import Any

from validators.br_identifiers import validate_cep, validate_cnpj, validate_cpf

VALIDATORS = {"cpf": validate_cpf, "cnpj": validate_cnpj, "cep": validate_cep}


def validate(field_name: str, value: Any, all_values: dict[str, Any]) -> list[str]:
    del all_values
    validator = VALIDATORS.get(field_name.casefold())
    if validator is None or value is None:
        return []
    return [] if validator(str(value)) else [f"invalid_{field_name.casefold()}"]

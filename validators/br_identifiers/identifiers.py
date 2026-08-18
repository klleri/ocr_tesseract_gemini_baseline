"""Deterministic validators isolated from the domain-neutral core."""

from __future__ import annotations

import re


def _digits(value: str) -> str:
    return re.sub(r"\D", "", value)


def validate_cpf(value: str) -> bool:
    digits = _digits(value)
    if len(digits) != 11 or len(set(digits)) == 1:
        return False
    for position in (9, 10):
        total = sum(int(digits[index]) * (position + 1 - index) for index in range(position))
        check = (total * 10 % 11) % 10
        if check != int(digits[position]):
            return False
    return True


def validate_cnpj(value: str) -> bool:
    digits = _digits(value)
    if len(digits) != 14 or len(set(digits)) == 1:
        return False
    for length, weights in (
        (12, [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]),
        (13, [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]),
    ):
        remainder = sum(int(digits[index]) * weights[index] for index in range(length)) % 11
        check = 0 if remainder < 2 else 11 - remainder
        if check != int(digits[length]):
            return False
    return True


def validate_cep(value: str) -> bool:
    return re.fullmatch(r"\d{5}-?\d{3}", value.strip()) is not None

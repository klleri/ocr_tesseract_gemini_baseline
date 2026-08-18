from __future__ import annotations

from document_intelligence.validation import run_configured_validators, validate_extracted_value
from validators.br_identifiers import validate_cep, validate_cnpj, validate_cpf


def _cpf_from_base(base: str) -> str:
    digits = base
    for position in (9, 10):
        total = sum(int(digits[index]) * (position + 1 - index) for index in range(position))
        digits += str((total * 10 % 11) % 10)
    return digits


def _cnpj_from_base(base: str) -> str:
    digits = base
    for length, weights in (
        (12, [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]),
        (13, [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]),
    ):
        remainder = sum(int(digits[index]) * weights[index] for index in range(length)) % 11
        digits += str(0 if remainder < 2 else 11 - remainder)
    return digits


def test_impossible_date_is_rejected():
    valid, message = validate_extracted_value(
        "2026-02-30", {"type": ["string", "null"], "format": "date"}
    )

    assert not valid
    assert message == "invalid_or_impossible_date"


def test_optional_br_validators_use_generated_synthetic_values():
    assert validate_cpf(_cpf_from_base("123456789"))
    assert validate_cnpj(_cnpj_from_base("123456780001"))
    assert validate_cep("00000-000")
    assert not validate_cpf("11111111111")


def test_profile_loaded_validator_stays_outside_generic_core():
    messages = run_configured_validators(
        ("validators.br_identifiers.plugin",), "cpf", "11111111111", {}
    )

    assert messages == ("invalid_cpf",)

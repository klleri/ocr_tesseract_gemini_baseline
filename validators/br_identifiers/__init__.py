"""Optional Brazilian identifier validators; never imported by the generic profile."""

from validators.br_identifiers.identifiers import validate_cep, validate_cnpj, validate_cpf

__all__ = ["validate_cep", "validate_cnpj", "validate_cpf"]

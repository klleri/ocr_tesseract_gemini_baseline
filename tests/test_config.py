from document_intelligence.config import AppConfig


def test_generic_profile_has_no_domain_validator():
    config = AppConfig.load("configs/profiles/profile_generic.yaml")

    assert config.profile_name == "profile_generic"
    assert config.validator_modules == ()


def test_domain_profile_activates_only_its_configured_validator():
    config = AppConfig.load("configs/profiles/profile_br_identifiers.yaml")

    assert config.profile_name == "profile_br_identifiers"
    assert config.validator_modules == ("validators.br_identifiers.plugin",)

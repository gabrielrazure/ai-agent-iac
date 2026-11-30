import pytest
from pydantic import ValidationError

from getter.core.config import Settings


@pytest.fixture(autouse=True)
def ambiente_limpo(monkeypatch):
    """Isola cada teste do .env e das variáveis da máquina de quem roda."""
    for nome in ("GETTER_ENVIRONMENT", "GETTER_LOG_LEVEL", "GETTER_ENABLE_APPLY"):
        monkeypatch.delenv(nome, raising=False)


def criar_settings() -> Settings:
    # _env_file=None ignora o .env local, para o teste depender só do que ele define.
    return Settings(_env_file=None)


def test_sem_configuracao_usa_padroes_seguros():
    settings = criar_settings()

    assert settings.environment == "dev"
    assert settings.log_level == "INFO"
    assert settings.enable_apply is False


def test_texto_false_vira_booleano_false(monkeypatch):
    # Com os.getenv, "false" seria uma string não vazia, ou seja, verdadeira num if.
    monkeypatch.setenv("GETTER_ENABLE_APPLY", "false")

    assert criar_settings().enable_apply is False


def test_ambiente_de_producao_e_rejeitado(monkeypatch):
    monkeypatch.setenv("GETTER_ENVIRONMENT", "prod")

    with pytest.raises(ValidationError):
        criar_settings()

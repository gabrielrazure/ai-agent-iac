"""Configuração central do Getter.

Toda variável de ambiente que o Getter usa é declarada aqui, com tipo e valor padrão.
A validação acontece na inicialização: se algo estiver errado, o programa falha logo,
em vez de quebrar no meio de um pedido.
"""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="GETTER_",  # GETTER_ENVIRONMENT, GETTER_LOG_LEVEL...
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",  # outras variáveis no .env não quebram a aplicação
    )

    # "prod" fica de fora de propósito: o MVP nunca toca produção.
    environment: Literal["dev", "hml"] = "dev"

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    # Seguro por padrão: o terraform apply só existe se alguém ligar explicitamente.
    enable_apply: bool = False


@lru_cache
def get_settings() -> Settings:
    """Lê a configuração uma única vez e reaproveita nas próximas chamadas."""
    return Settings()

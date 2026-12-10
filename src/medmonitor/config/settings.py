"""Configurações do sistema, lidas das variáveis de ambiente e do arquivo ``.env``.

Nada é lido quando o arquivo é importado: chame ``get_settings()`` quando precisar dos valores.
As chaves ficam em ``SecretStr`` para não aparecerem em logs nem no ``repr``.
"""

# permite usar tipos como "str | None" sem problemas de ordem de definição
from __future__ import annotations

# re: expressões regulares, usado para validar a região do Azure
import re

# dataclass: cria classes simples só para guardar dados
from dataclasses import dataclass, field

# lru_cache: guarda o resultado de uma função para não recalcular
from functools import lru_cache

# Path: representa caminhos de pasta/arquivo de forma segura
from pathlib import Path

# SecretStr: texto secreto; field_validator: valida/ajusta um campo
from pydantic import SecretStr, field_validator

# BaseSettings: classe que lê configuração do ambiente
from pydantic_settings import BaseSettings, SettingsConfigDict

# só aceita região com letras minúsculas e números (ex: brazilsouth)
_REGION_PATTERN = re.compile(r"^[a-z0-9]+$")


class ConfigurationError(RuntimeError):
    """Erro lançado quando falta uma configuração obrigatória ou ela é inválida."""


# frozen: não deixa alterar depois de criado; slots: usa menos memória
@dataclass(frozen=True, slots=True)
class AzureSpeechCredentials:
    """Credenciais do Azure AI Speech (fala para texto)."""

    # repr=False: a chave não aparece quando o objeto é impresso
    key: str = field(repr=False)
    region: str


@dataclass(frozen=True, slots=True)
class AzureLanguageCredentials:
    """Credenciais do Azure AI Language (sentimento, entidades, frases-chave)."""

    # repr=False: a chave não aparece quando o objeto é impresso
    key: str = field(repr=False)
    endpoint: str


class Settings(BaseSettings):
    """Toda a configuração do sistema. O nome da variável de ambiente é o nome do
    campo em maiúsculas (ex: ``azure_speech_key`` vira ``AZURE_SPEECH_KEY``)."""

    model_config = SettingsConfigDict(
        # lê as variáveis do arquivo .env, se ele existir
        env_file=".env",
        env_file_encoding="utf-8",
        # ignora variáveis desconhecidas em vez de dar erro
        extra="ignore",
        # impede mudar os valores depois de carregados
        frozen=True,
    )

    # pasta onde ficam os dados baixados
    data_dir: Path = Path("data")

    # Azure AI Speech: chave + região (portal Azure > recurso > "Keys and Endpoint")
    azure_speech_key: SecretStr | None = None
    azure_speech_region: str | None = None

    # Azure AI Language: chave + endpoint (mesmo lugar no portal)
    azure_language_key: SecretStr | None = None
    azure_language_endpoint: str | None = None

    # roda este validador nos 4 campos do Azure, antes da validação normal
    @field_validator(
        "azure_speech_key",
        "azure_speech_region",
        "azure_language_key",
        "azure_language_endpoint",
        mode="before",
    )
    @classmethod
    def _blank_to_none(cls, value: object) -> object:
        """Uma linha ``AZURE_X=`` vazia no ``.env`` significa "não configurado"."""
        # só mexe se o valor for texto
        if isinstance(value, str):
            # tira os espaços do começo e do fim
            stripped = value.strip()
            # texto vazio vira None
            return stripped or None
        return value

    @field_validator("azure_speech_region")
    @classmethod
    def _normalize_region(cls, value: str | None) -> str | None:
        # sem região, não tem o que ajustar
        if value is None:
            return None
        # o portal mostra "Brazil South", mas a API quer "brazilsouth"
        region = value.lower().replace(" ", "")
        # se tiver caractere estranho, avisa o erro
        if not _REGION_PATTERN.fullmatch(region):
            msg = "AZURE_SPEECH_REGION must be a region identifier such as 'brazilsouth'"
            raise ValueError(msg)
        return region

    @field_validator("azure_language_endpoint")
    @classmethod
    def _normalize_endpoint(cls, value: str | None) -> str | None:
        # sem endpoint, não tem o que ajustar
        if value is None:
            return None
        # exige https para a chave não viajar sem proteção
        if not value.startswith("https://"):
            msg = "AZURE_LANGUAGE_ENDPOINT must start with https://"
            raise ValueError(msg)
        # tira a barra do final para montar as URLs sem barra dupla
        return value.rstrip("/")

    # -- Azure Speech ----------------------------------------------------------
    def azure_speech_credentials(self) -> AzureSpeechCredentials | None:
        """Devolve as credenciais, ou ``None`` se o Azure Speech não está configurado."""
        # se faltar a chave ou a região, não está configurado
        if self.azure_speech_key is None or self.azure_speech_region is None:
            return None
        return AzureSpeechCredentials(
            # get_secret_value mostra o valor real da chave
            key=self.azure_speech_key.get_secret_value(),
            region=self.azure_speech_region,
        )

    def require_azure_speech(self) -> AzureSpeechCredentials:
        """Devolve as credenciais ou lança um ``ConfigurationError`` explicando o que fazer."""
        credentials = self.azure_speech_credentials()
        # sem credenciais, avisa o que precisa preencher
        if credentials is None:
            msg = (
                "Azure Speech is not configured. "
                "Set AZURE_SPEECH_KEY and AZURE_SPEECH_REGION in your .env file "
                "(see .env.example)."
            )
            raise ConfigurationError(msg)
        return credentials

    # -- Azure Language --------------------------------------------------------
    def azure_language_credentials(self) -> AzureLanguageCredentials | None:
        """Devolve as credenciais, ou ``None`` se o Azure Language não está configurado."""
        # se faltar a chave ou o endpoint, não está configurado
        if self.azure_language_key is None or self.azure_language_endpoint is None:
            return None
        return AzureLanguageCredentials(
            # get_secret_value mostra o valor real da chave
            key=self.azure_language_key.get_secret_value(),
            endpoint=self.azure_language_endpoint,
        )

    def require_azure_language(self) -> AzureLanguageCredentials:
        """Devolve as credenciais ou lança um ``ConfigurationError`` explicando o que fazer."""
        credentials = self.azure_language_credentials()
        # sem credenciais, avisa o que precisa preencher
        if credentials is None:
            msg = (
                "Azure Language is not configured. "
                "Set AZURE_LANGUAGE_KEY and AZURE_LANGUAGE_ENDPOINT in your .env file "
                "(see .env.example)."
            )
            raise ConfigurationError(msg)
        return credentials


# guarda o resultado: as configurações são lidas só uma vez
@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Devolve as configurações do processo (com cache). Os testes podem usar ``cache_clear()``."""
    return Settings()

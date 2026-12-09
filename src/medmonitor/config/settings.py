"""Application settings loaded from environment variables and an optional ``.env`` file.

Nothing is read at import time: call :func:`get_settings` when you need the values.
Secrets are wrapped in :class:`pydantic.SecretStr` so they never leak into logs or reprs.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_REGION_PATTERN = re.compile(r"^[a-z0-9]+$")


class ConfigurationError(RuntimeError):
    """Raised when a required setting is missing or invalid."""


@dataclass(frozen=True, slots=True)
class AzureSpeechCredentials:
    """Credentials for Azure AI Speech (speech-to-text)."""

    key: str = field(repr=False)
    region: str


@dataclass(frozen=True, slots=True)
class AzureLanguageCredentials:
    """Credentials for Azure AI Language (sentiment, entities, key phrases)."""

    key: str = field(repr=False)
    endpoint: str


class Settings(BaseSettings):
    """All runtime configuration of the system. Environment variable names are the
    upper-cased field names (e.g. ``azure_speech_key`` -> ``AZURE_SPEECH_KEY``)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )

    app_env: Literal["development", "test", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    data_dir: Path = Path("data")

    # Azure AI Speech: key + region (Azure portal > resource > "Keys and Endpoint").
    azure_speech_key: SecretStr | None = None
    azure_speech_region: str | None = None

    # Azure AI Language: key + endpoint (same place in the portal).
    azure_language_key: SecretStr | None = None
    azure_language_endpoint: str | None = None

    @field_validator(
        "azure_speech_key",
        "azure_speech_region",
        "azure_language_key",
        "azure_language_endpoint",
        mode="before",
    )
    @classmethod
    def _blank_to_none(cls, value: object) -> object:
        """An empty ``AZURE_X=`` line in ``.env`` means "not configured"."""
        if isinstance(value, str):
            stripped = value.strip()
            return stripped or None
        return value

    @field_validator("azure_speech_region")
    @classmethod
    def _normalize_region(cls, value: str | None) -> str | None:
        if value is None:
            return None
        # The portal shows "Brazil South"; the API wants the identifier "brazilsouth".
        region = value.lower().replace(" ", "")
        if not _REGION_PATTERN.fullmatch(region):
            msg = "AZURE_SPEECH_REGION must be a region identifier such as 'brazilsouth'"
            raise ValueError(msg)
        return region

    @field_validator("azure_language_endpoint")
    @classmethod
    def _normalize_endpoint(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not value.startswith("https://"):
            msg = "AZURE_LANGUAGE_ENDPOINT must start with https://"
            raise ValueError(msg)
        return value.rstrip("/")

    # -- Azure Speech ----------------------------------------------------------
    def azure_speech_credentials(self) -> AzureSpeechCredentials | None:
        """Return the credentials, or ``None`` when Azure Speech is not configured."""
        if self.azure_speech_key is None or self.azure_speech_region is None:
            return None
        return AzureSpeechCredentials(
            key=self.azure_speech_key.get_secret_value(),
            region=self.azure_speech_region,
        )

    def require_azure_speech(self) -> AzureSpeechCredentials:
        """Return the credentials or raise an actionable :class:`ConfigurationError`."""
        credentials = self.azure_speech_credentials()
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
        """Return the credentials, or ``None`` when Azure Language is not configured."""
        if self.azure_language_key is None or self.azure_language_endpoint is None:
            return None
        return AzureLanguageCredentials(
            key=self.azure_language_key.get_secret_value(),
            endpoint=self.azure_language_endpoint,
        )

    def require_azure_language(self) -> AzureLanguageCredentials:
        """Return the credentials or raise an actionable :class:`ConfigurationError`."""
        credentials = self.azure_language_credentials()
        if credentials is None:
            msg = (
                "Azure Language is not configured. "
                "Set AZURE_LANGUAGE_KEY and AZURE_LANGUAGE_ENDPOINT in your .env file "
                "(see .env.example)."
            )
            raise ConfigurationError(msg)
        return credentials


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide settings (cached). Tests may call ``cache_clear()``."""
    return Settings()

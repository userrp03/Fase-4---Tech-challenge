"""Shared fixtures. Every test runs isolated from the developer's real environment."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from medmonitor.config.settings import Settings, get_settings

_ENV_VARS = (
    "APP_ENV",
    "LOG_LEVEL",
    "DATA_DIR",
    "AZURE_SPEECH_KEY",
    "AZURE_SPEECH_REGION",
    "AZURE_LANGUAGE_KEY",
    "AZURE_LANGUAGE_ENDPOINT",
)


@pytest.fixture(autouse=True)
def _isolated_environment(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[None]:
    """No test may read the developer's real ``.env`` or environment variables."""
    for name in _ENV_VARS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(tmp_path)  # a ".env" in the repo root is therefore never found
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def configured_settings() -> Settings:
    """Settings with every Azure credential filled in with fake values."""
    return Settings(
        _env_file=None,
        azure_speech_key="speech-secret-123",
        azure_speech_region="brazilsouth",
        azure_language_key="language-secret-456",
        azure_language_endpoint="https://example.cognitiveservices.azure.com",
    )

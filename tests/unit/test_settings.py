from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from medmonitor.config.settings import ConfigurationError, Settings, get_settings

pytestmark = pytest.mark.unit


def test_defaults_have_azure_unconfigured() -> None:
    settings = Settings(_env_file=None)

    assert settings.azure_speech_credentials() is None
    assert settings.azure_language_credentials() is None
    assert settings.app_env == "development"


def test_blank_values_from_env_example_mean_not_configured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AZURE_SPEECH_KEY", "")
    monkeypatch.setenv("AZURE_SPEECH_REGION", "   ")

    settings = Settings(_env_file=None)

    assert settings.azure_speech_key is None
    assert settings.azure_speech_region is None
    assert settings.azure_speech_credentials() is None


def test_reads_credentials_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AZURE_SPEECH_KEY", "abc")
    monkeypatch.setenv("AZURE_SPEECH_REGION", "brazilsouth")

    credentials = Settings(_env_file=None).require_azure_speech()

    assert credentials.key == "abc"
    assert credentials.region == "brazilsouth"


def test_reads_dotenv_file(tmp_path: Path) -> None:
    env_file = tmp_path / "custom.env"
    env_file.write_text(
        "AZURE_LANGUAGE_KEY=from-file\n"
        "AZURE_LANGUAGE_ENDPOINT=https://x.cognitiveservices.azure.com/\n",
        encoding="utf-8",
    )

    credentials = Settings(_env_file=env_file).require_azure_language()

    assert credentials.key == "from-file"
    assert credentials.endpoint == "https://x.cognitiveservices.azure.com"  # slash trimmed


def test_region_display_name_is_normalized() -> None:
    settings = Settings(_env_file=None, azure_speech_region="Brazil South")

    assert settings.azure_speech_region == "brazilsouth"


def test_region_with_invalid_characters_is_rejected() -> None:
    with pytest.raises(ValidationError, match="region identifier"):
        Settings(_env_file=None, azure_speech_region="brazil/south")


def test_endpoint_must_be_https() -> None:
    with pytest.raises(ValidationError, match="https"):
        Settings(_env_file=None, azure_language_endpoint="http://insecure.example.com")


def test_secret_never_appears_in_repr(configured_settings: Settings) -> None:
    rendered = repr(configured_settings) + repr(configured_settings.azure_speech_credentials())

    assert "speech-secret-123" not in rendered
    assert "language-secret-456" not in rendered


def test_require_raises_actionable_error_when_missing() -> None:
    settings = Settings(_env_file=None)

    with pytest.raises(ConfigurationError, match="AZURE_SPEECH_KEY"):
        settings.require_azure_speech()
    with pytest.raises(ConfigurationError, match="AZURE_LANGUAGE_ENDPOINT"):
        settings.require_azure_language()


def test_partial_configuration_counts_as_not_configured() -> None:
    settings = Settings(_env_file=None, azure_speech_region="brazilsouth")

    assert settings.azure_speech_credentials() is None


def test_get_settings_is_cached() -> None:
    assert get_settings() is get_settings()

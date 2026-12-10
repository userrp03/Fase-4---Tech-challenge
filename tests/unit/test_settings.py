# permite usar tipos como "str | None" sem problemas de ordem de definição
from __future__ import annotations

# Path: representa caminhos de pasta/arquivo de forma segura
from pathlib import Path

# pytest: framework de testes
import pytest

# ValidationError: erro que o pydantic lança quando um valor é inválido
from pydantic import ValidationError

from medmonitor.config.settings import ConfigurationError, Settings, get_settings

# marca todos os testes deste arquivo como "unit"
pytestmark = pytest.mark.unit


def test_defaults_have_azure_unconfigured() -> None:
    # sem .env e sem variáveis, nada está configurado
    settings = Settings(_env_file=None)

    assert settings.azure_speech_credentials() is None
    assert settings.azure_language_credentials() is None


def test_blank_values_from_env_example_mean_not_configured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # simula as linhas vazias do .env.example: uma vazia e outra só com espaços
    monkeypatch.setenv("AZURE_SPEECH_KEY", "")
    monkeypatch.setenv("AZURE_SPEECH_REGION", "   ")

    settings = Settings(_env_file=None)

    # valor vazio vira None, ou seja, "não configurado"
    assert settings.azure_speech_key is None
    assert settings.azure_speech_region is None
    assert settings.azure_speech_credentials() is None


def test_reads_credentials_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    # define as variáveis de ambiente como se fossem reais
    monkeypatch.setenv("AZURE_SPEECH_KEY", "abc")
    monkeypatch.setenv("AZURE_SPEECH_REGION", "brazilsouth")

    credentials = Settings(_env_file=None).require_azure_speech()

    assert credentials.key == "abc"
    assert credentials.region == "brazilsouth"


def test_reads_dotenv_file(tmp_path: Path) -> None:
    # cria um arquivo .env de teste numa pasta temporária
    env_file = tmp_path / "custom.env"
    env_file.write_text(
        "AZURE_LANGUAGE_KEY=from-file\n"
        "AZURE_LANGUAGE_ENDPOINT=https://x.cognitiveservices.azure.com/\n",
        encoding="utf-8",
    )

    credentials = Settings(_env_file=env_file).require_azure_language()

    assert credentials.key == "from-file"
    # a barra do final foi removida
    assert credentials.endpoint == "https://x.cognitiveservices.azure.com"


def test_region_display_name_is_normalized() -> None:
    # "Brazil South" (nome do portal) vira "brazilsouth" (identificador da API)
    settings = Settings(_env_file=None, azure_speech_region="Brazil South")

    assert settings.azure_speech_region == "brazilsouth"


def test_region_with_invalid_characters_is_rejected() -> None:
    # a barra não é permitida numa região
    with pytest.raises(ValidationError, match="region identifier"):
        Settings(_env_file=None, azure_speech_region="brazil/south")


def test_endpoint_must_be_https() -> None:
    # endpoint sem https deve ser recusado
    with pytest.raises(ValidationError, match="https"):
        Settings(_env_file=None, azure_language_endpoint="http://insecure.example.com")


def test_secret_never_appears_in_repr(configured_settings: Settings) -> None:
    # junta tudo o que seria impresso das configurações e das credenciais
    rendered = repr(configured_settings) + repr(configured_settings.azure_speech_credentials())

    # as chaves não podem aparecer no texto
    assert "speech-secret-123" not in rendered
    assert "language-secret-456" not in rendered


def test_require_raises_actionable_error_when_missing() -> None:
    settings = Settings(_env_file=None)

    # o erro deve dizer o nome da variável que falta
    with pytest.raises(ConfigurationError, match="AZURE_SPEECH_KEY"):
        settings.require_azure_speech()
    with pytest.raises(ConfigurationError, match="AZURE_LANGUAGE_ENDPOINT"):
        settings.require_azure_language()


def test_partial_configuration_counts_as_not_configured() -> None:
    # só a região, sem a chave: ainda não está configurado
    settings = Settings(_env_file=None, azure_speech_region="brazilsouth")

    assert settings.azure_speech_credentials() is None


def test_get_settings_is_cached() -> None:
    # duas chamadas devolvem exatamente o mesmo objeto
    assert get_settings() is get_settings()

"""Fixtures compartilhadas. Todo teste roda isolado do ambiente real de quem desenvolve."""

# permite usar tipos como "str | None" sem problemas de ordem de definição
from __future__ import annotations

# Iterator: tipo usado pelas fixtures que têm "yield"
from collections.abc import Iterator

# Path: representa caminhos de pasta/arquivo de forma segura
from pathlib import Path

# pytest: framework de testes
import pytest

from medmonitor.config.settings import Settings, get_settings

# variáveis de ambiente que os testes não podem enxergar
_ENV_VARS = (
    "DATA_DIR",
    "AZURE_SPEECH_KEY",
    "AZURE_SPEECH_REGION",
    "AZURE_LANGUAGE_KEY",
    "AZURE_LANGUAGE_ENDPOINT",
)


# autouse: roda sozinha em todos os testes, sem precisar pedir
@pytest.fixture(autouse=True)
def _isolated_environment(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[None]:
    """Nenhum teste pode ler o ``.env`` nem as variáveis de ambiente reais."""
    # apaga cada variável do ambiente (sem erro se ela não existir)
    for name in _ENV_VARS:
        monkeypatch.delenv(name, raising=False)
    # entra numa pasta temporária, então o ".env" da raiz do projeto nunca é encontrado
    monkeypatch.chdir(tmp_path)
    # limpa o cache para o teste não pegar configurações de outro
    get_settings.cache_clear()
    # aqui o teste roda
    yield
    # limpa de novo depois do teste
    get_settings.cache_clear()


@pytest.fixture
def configured_settings() -> Settings:
    """Configurações com todas as credenciais do Azure preenchidas com valores falsos."""
    return Settings(
        # não lê nenhum arquivo .env
        _env_file=None,
        azure_speech_key="speech-secret-123",
        azure_speech_region="brazilsouth",
        azure_language_key="language-secret-456",
        azure_language_endpoint="https://example.cognitiveservices.azure.com",
    )

"""Testes rápidos para ver se o Azure aceita as credenciais configuradas.

Cada teste faz uma chamada barata (pedir um token no Speech, analisar uma frase no Language)
e nunca mostra a chave na saída.
"""

# permite usar tipos como "str | None" sem problemas de ordem de definição
from __future__ import annotations

# dataclass: cria classes simples só para guardar dados
from dataclasses import dataclass

# Literal: limita um texto a alguns valores possíveis
from typing import Literal

# httpx: biblioteca para fazer chamadas HTTP
import httpx

from medmonitor.config.settings import Settings

# os três resultados possíveis de uma checagem
CheckStatus = Literal["ok", "not_configured", "failed"]

# endereço para pedir o token do Speech (o {region} é trocado depois)
_SPEECH_TOKEN_URL = "https://{region}.api.cognitive.microsoft.com/sts/v1.0/issueToken"  # noqa: S105
# caminho do serviço de análise de texto do Language
_LANGUAGE_PATH = "/language/:analyze-text"
# versão da API do Language que estamos usando
_LANGUAGE_API_VERSION = "2023-04-01"


# frozen: não deixa alterar depois de criado; slots: usa menos memória
@dataclass(frozen=True, slots=True)
class CheckResult:
    """Resultado da checagem de um serviço."""

    # nome do serviço checado
    service: str
    # ok, não configurado ou falhou
    status: CheckStatus
    # explicação curta do que aconteceu
    detail: str


def _failure_detail(status_code: int, *, hint_401: str, hint_404: str | None = None) -> str:
    # 401 e 403 significam chave recusada: mostra a dica de chave
    if status_code in (401, 403):
        return f"HTTP {status_code}: {hint_401}"
    # 404 só tem dica própria se alguém passou uma
    if status_code == 404 and hint_404 is not None:
        return f"HTTP 404: {hint_404}"
    # qualquer outro erro mostra só o código
    return f"HTTP {status_code}"


def check_speech(settings: Settings, client: httpx.Client) -> CheckResult:
    """Pede um token curto ao Azure Speech; se der certo, a chave e a região combinam."""
    service = "azure-speech"
    credentials = settings.azure_speech_credentials()
    # sem credenciais, nem tenta chamar o serviço
    if credentials is None:
        return CheckResult(
            service,
            "not_configured",
            "set AZURE_SPEECH_KEY and AZURE_SPEECH_REGION in .env",
        )
    try:
        # pede o token enviando a chave no cabeçalho
        response = client.post(
            _SPEECH_TOKEN_URL.format(region=credentials.region),
            headers={"Ocp-Apim-Subscription-Key": credentials.key},
        )
    except httpx.HTTPError as error:
        # erro de rede: devolve só o tipo do erro (sem dados sensíveis)
        return CheckResult(service, "failed", f"network error: {type(error).__name__}")
    # 200 quer dizer que o Azure aceitou a chave
    if response.status_code == httpx.codes.OK:
        return CheckResult(service, "ok", f"token issued (region {credentials.region})")
    # qualquer outra resposta é falha, com uma dica de como resolver
    detail = _failure_detail(
        response.status_code,
        hint_401="invalid key, or the key does not belong to this region",
    )
    return CheckResult(service, "failed", detail)


def check_language(settings: Settings, client: httpx.Client) -> CheckResult:
    """Analisa o sentimento de uma frase; se der certo, a chave e o endpoint combinam."""
    service = "azure-language"
    credentials = settings.azure_language_credentials()
    # sem credenciais, nem tenta chamar o serviço
    if credentials is None:
        return CheckResult(
            service,
            "not_configured",
            "set AZURE_LANGUAGE_KEY and AZURE_LANGUAGE_ENDPOINT in .env",
        )
    # corpo do pedido: análise de sentimento de uma frase curta em português
    body = {
        "kind": "SentimentAnalysis",
        "parameters": {"modelVersion": "latest"},
        "analysisInput": {"documents": [{"id": "1", "language": "pt", "text": "Estou bem."}]},
    }
    try:
        # envia o pedido com a chave no cabeçalho
        response = client.post(
            f"{credentials.endpoint}{_LANGUAGE_PATH}",
            params={"api-version": _LANGUAGE_API_VERSION},
            headers={"Ocp-Apim-Subscription-Key": credentials.key},
            json=body,
        )
    except httpx.HTTPError as error:
        # erro de rede: devolve só o tipo do erro (sem dados sensíveis)
        return CheckResult(service, "failed", f"network error: {type(error).__name__}")
    # 200 quer dizer que a análise funcionou
    if response.status_code == httpx.codes.OK:
        return CheckResult(service, "ok", "sentiment analysis succeeded")
    # qualquer outra resposta é falha, com uma dica de como resolver
    detail = _failure_detail(
        response.status_code,
        hint_401="invalid key for this endpoint",
        hint_404="endpoint not found; check AZURE_LANGUAGE_ENDPOINT",
    )
    return CheckResult(service, "failed", detail)


def run_checks(settings: Settings, client: httpx.Client) -> list[CheckResult]:
    """Roda todas as checagens do Azure."""
    return [check_speech(settings, client), check_language(settings, client)]

"""Lightweight checks that the configured Azure credentials are accepted by the service.

Each check makes one cheap request (a token request for Speech, a one-sentence sentiment
call for Language) and never puts the key in its output.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import httpx

from medmonitor.config.settings import Settings

CheckStatus = Literal["ok", "not_configured", "failed"]

_SPEECH_TOKEN_URL = "https://{region}.api.cognitive.microsoft.com/sts/v1.0/issueToken"  # noqa: S105
_LANGUAGE_PATH = "/language/:analyze-text"
_LANGUAGE_API_VERSION = "2023-04-01"


@dataclass(frozen=True, slots=True)
class CheckResult:
    """Outcome of one service check."""

    service: str
    status: CheckStatus
    detail: str


def _failure_detail(status_code: int, *, hint_401: str, hint_404: str | None = None) -> str:
    if status_code in (401, 403):
        return f"HTTP {status_code}: {hint_401}"
    if status_code == 404 and hint_404 is not None:
        return f"HTTP 404: {hint_404}"
    return f"HTTP {status_code}"


def check_speech(settings: Settings, client: httpx.Client) -> CheckResult:
    """Ask Azure AI Speech for a short-lived token; success proves key and region match."""
    service = "azure-speech"
    credentials = settings.azure_speech_credentials()
    if credentials is None:
        return CheckResult(
            service,
            "not_configured",
            "set AZURE_SPEECH_KEY and AZURE_SPEECH_REGION in .env",
        )
    try:
        response = client.post(
            _SPEECH_TOKEN_URL.format(region=credentials.region),
            headers={"Ocp-Apim-Subscription-Key": credentials.key},
        )
    except httpx.HTTPError as error:
        return CheckResult(service, "failed", f"network error: {type(error).__name__}")
    if response.status_code == httpx.codes.OK:
        return CheckResult(service, "ok", f"token issued (region {credentials.region})")
    detail = _failure_detail(
        response.status_code,
        hint_401="invalid key, or the key does not belong to this region",
    )
    return CheckResult(service, "failed", detail)


def check_language(settings: Settings, client: httpx.Client) -> CheckResult:
    """Run a one-sentence sentiment analysis; success proves key and endpoint match."""
    service = "azure-language"
    credentials = settings.azure_language_credentials()
    if credentials is None:
        return CheckResult(
            service,
            "not_configured",
            "set AZURE_LANGUAGE_KEY and AZURE_LANGUAGE_ENDPOINT in .env",
        )
    body = {
        "kind": "SentimentAnalysis",
        "parameters": {"modelVersion": "latest"},
        "analysisInput": {"documents": [{"id": "1", "language": "pt", "text": "Estou bem."}]},
    }
    try:
        response = client.post(
            f"{credentials.endpoint}{_LANGUAGE_PATH}",
            params={"api-version": _LANGUAGE_API_VERSION},
            headers={"Ocp-Apim-Subscription-Key": credentials.key},
            json=body,
        )
    except httpx.HTTPError as error:
        return CheckResult(service, "failed", f"network error: {type(error).__name__}")
    if response.status_code == httpx.codes.OK:
        return CheckResult(service, "ok", "sentiment analysis succeeded")
    detail = _failure_detail(
        response.status_code,
        hint_401="invalid key for this endpoint",
        hint_404="endpoint not found; check AZURE_LANGUAGE_ENDPOINT",
    )
    return CheckResult(service, "failed", detail)


def run_checks(settings: Settings, client: httpx.Client) -> list[CheckResult]:
    """Run every Azure check."""
    return [check_speech(settings, client), check_language(settings, client)]

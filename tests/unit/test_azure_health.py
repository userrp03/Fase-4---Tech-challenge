from __future__ import annotations

from collections.abc import Callable

import httpx
import pytest

from medmonitor.adapters.azure.health import (
    CheckResult,
    check_language,
    check_speech,
    run_checks,
)
from medmonitor.config.settings import Settings
from medmonitor.interfaces.cli.check_azure import exit_code, run

pytestmark = pytest.mark.unit

Handler = Callable[[httpx.Request], httpx.Response]


def _client(handler: Handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_speech_not_configured_makes_no_request() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        pytest.fail("no request expected")

    result = check_speech(Settings(_env_file=None), _client(handler))

    assert result.status == "not_configured"
    assert "AZURE_SPEECH_KEY" in result.detail


def test_speech_ok_sends_key_header_to_regional_endpoint(configured_settings: Settings) -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, text="token")

    result = check_speech(configured_settings, _client(handler))

    assert result.status == "ok"
    assert seen[0].url.host == "brazilsouth.api.cognitive.microsoft.com"
    assert seen[0].headers["Ocp-Apim-Subscription-Key"] == "speech-secret-123"


def test_speech_401_explains_key_or_region(configured_settings: Settings) -> None:
    result = check_speech(configured_settings, _client(lambda _: httpx.Response(401)))

    assert result.status == "failed"
    assert "HTTP 401" in result.detail
    assert "region" in result.detail


def test_language_ok_posts_sentiment_request(configured_settings: Settings) -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"results": {}})

    result = check_language(configured_settings, _client(handler))

    assert result.status == "ok"
    assert seen[0].url.path == "/language/:analyze-text"
    assert seen[0].url.params["api-version"] == "2023-04-01"
    assert seen[0].headers["Ocp-Apim-Subscription-Key"] == "language-secret-456"


def test_language_404_points_to_endpoint(configured_settings: Settings) -> None:
    result = check_language(configured_settings, _client(lambda _: httpx.Response(404)))

    assert result.status == "failed"
    assert "AZURE_LANGUAGE_ENDPOINT" in result.detail


def test_network_error_is_reported_without_raising(configured_settings: Settings) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("boom")

    result = check_speech(configured_settings, _client(handler))

    assert result.status == "failed"
    assert "ConnectError" in result.detail


def test_keys_never_leak_into_results(configured_settings: Settings) -> None:
    results = run_checks(configured_settings, _client(lambda _: httpx.Response(401)))

    rendered = " ".join(f"{r.service} {r.detail}" for r in results)
    assert "speech-secret-123" not in rendered
    assert "language-secret-456" not in rendered


@pytest.mark.parametrize(
    ("statuses", "expected"),
    [
        (["ok", "ok"], 0),
        (["ok", "not_configured"], 2),
        (["failed", "not_configured"], 1),
        (["failed", "ok"], 1),
    ],
)
def test_exit_code(statuses: list[str], expected: int) -> None:
    results = [CheckResult(f"s{i}", status, "") for i, status in enumerate(statuses)]  # type: ignore[arg-type]

    assert exit_code(results) == expected


def test_cli_run_prints_one_line_per_service(capsys: pytest.CaptureFixture[str]) -> None:
    code = run(Settings(_env_file=None), _client(lambda _: httpx.Response(200)))

    output = capsys.readouterr().out.splitlines()
    assert code == 2
    assert len(output) == 2
    assert all("[ -- ]" in line for line in output)

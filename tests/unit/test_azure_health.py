# permite usar tipos como "str | None" sem problemas de ordem de definição
from __future__ import annotations

# Callable: tipo de uma função recebida como parâmetro
from collections.abc import Callable

# httpx: biblioteca para fazer chamadas HTTP
import httpx

# pytest: framework de testes
import pytest

from medmonitor.adapters.azure.health import (
    CheckResult,
    check_language,
    check_speech,
    run_checks,
)
from medmonitor.config.settings import Settings
from medmonitor.interfaces.cli.check_azure import exit_code, run

# marca todos os testes deste arquivo como "unit"
pytestmark = pytest.mark.unit

# tipo de uma função que recebe um pedido e devolve uma resposta
Handler = Callable[[httpx.Request], httpx.Response]


def _client(handler: Handler) -> httpx.Client:
    # cliente falso: em vez de ir para a internet, chama o handler
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_speech_not_configured_makes_no_request() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        # se alguma chamada chegar aqui, o teste falha
        pytest.fail("no request expected")

    result = check_speech(Settings(_env_file=None), _client(handler))

    # sem configuração, o resultado avisa qual variável falta
    assert result.status == "not_configured"
    assert "AZURE_SPEECH_KEY" in result.detail


def test_speech_ok_sends_key_header_to_regional_endpoint(configured_settings: Settings) -> None:
    # guarda os pedidos recebidos para conferir depois
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, text="token")

    result = check_speech(configured_settings, _client(handler))

    assert result.status == "ok"
    # o endereço usa a região configurada
    assert seen[0].url.host == "brazilsouth.api.cognitive.microsoft.com"
    # a chave foi enviada no cabeçalho
    assert seen[0].headers["Ocp-Apim-Subscription-Key"] == "speech-secret-123"


def test_speech_401_explains_key_or_region(configured_settings: Settings) -> None:
    # o servidor falso sempre responde 401 (não autorizado)
    result = check_speech(configured_settings, _client(lambda _: httpx.Response(401)))

    assert result.status == "failed"
    assert "HTTP 401" in result.detail
    # a mensagem menciona a região como possível causa
    assert "region" in result.detail


def test_language_ok_posts_sentiment_request(configured_settings: Settings) -> None:
    # guarda os pedidos recebidos para conferir depois
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"results": {}})

    result = check_language(configured_settings, _client(handler))

    assert result.status == "ok"
    # confere o caminho, a versão da API e a chave enviada
    assert seen[0].url.path == "/language/:analyze-text"
    assert seen[0].url.params["api-version"] == "2023-04-01"
    assert seen[0].headers["Ocp-Apim-Subscription-Key"] == "language-secret-456"


def test_language_404_points_to_endpoint(configured_settings: Settings) -> None:
    # o servidor falso sempre responde 404 (não encontrado)
    result = check_language(configured_settings, _client(lambda _: httpx.Response(404)))

    assert result.status == "failed"
    # a mensagem manda conferir a variável do endpoint
    assert "AZURE_LANGUAGE_ENDPOINT" in result.detail


def test_network_error_is_reported_without_raising(configured_settings: Settings) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        # simula a internet fora do ar
        raise httpx.ConnectError("boom")

    result = check_speech(configured_settings, _client(handler))

    # o erro vira um resultado "failed" em vez de derrubar o programa
    assert result.status == "failed"
    assert "ConnectError" in result.detail


def test_keys_never_leak_into_results(configured_settings: Settings) -> None:
    results = run_checks(configured_settings, _client(lambda _: httpx.Response(401)))

    # junta todo o texto dos resultados e confere que nenhuma chave aparece
    rendered = " ".join(f"{r.service} {r.detail}" for r in results)
    assert "speech-secret-123" not in rendered
    assert "language-secret-456" not in rendered


# testa várias combinações de status com o resultado esperado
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
    # monta um resultado para cada status (o type: ignore é porque o status vem como texto)
    results = [CheckResult(f"s{i}", status, "") for i, status in enumerate(statuses)]  # type: ignore[arg-type]

    assert exit_code(results) == expected


def test_cli_run_prints_one_line_per_service(capsys: pytest.CaptureFixture[str]) -> None:
    code = run(Settings(_env_file=None), _client(lambda _: httpx.Response(200)))

    # capsys captura o que foi impresso no terminal
    output = capsys.readouterr().out.splitlines()
    # sem configuração o código é 2, com uma linha por serviço
    assert code == 2
    assert len(output) == 2
    assert all("[ -- ]" in line for line in output)

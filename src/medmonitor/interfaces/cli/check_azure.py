"""Comando para verificar as credenciais do Azure que estão no ``.env``.

    python -m medmonitor.interfaces.cli.check_azure

Código de saída: 0 = tudo OK, 1 = algum serviço falhou, 2 = algo não está configurado.
"""

# permite usar tipos como "str | None" sem problemas de ordem de definição
from __future__ import annotations

# httpx: biblioteca para fazer chamadas HTTP
import httpx

from medmonitor.adapters.azure.health import CheckResult, run_checks
from medmonitor.config.settings import Settings, get_settings

# texto mostrado no começo de cada linha, de acordo com o resultado
_ICONS = {"ok": "[ OK ]", "not_configured": "[ -- ]", "failed": "[FAIL]"}


def exit_code(results: list[CheckResult]) -> int:
    """Transforma os resultados num código de saída (falha pesa mais que falta de configuração)."""
    # se algum falhou, o código é 1
    if any(result.status == "failed" for result in results):
        return 1
    # se nenhum falhou mas algum não está configurado, o código é 2
    if any(result.status == "not_configured" for result in results):
        return 2
    # tudo certo
    return 0


def run(settings: Settings, client: httpx.Client) -> int:
    """Roda as checagens, mostra uma linha por serviço e devolve o código de saída."""
    results = run_checks(settings, client)
    # imprime o resultado de cada serviço
    for result in results:
        print(f"{_ICONS[result.status]} {result.service}: {result.detail}")
    return exit_code(results)


def main() -> int:
    # cliente HTTP que desiste da chamada depois de 10 segundos
    with httpx.Client(timeout=10.0) as client:
        return run(get_settings(), client)


# só executa quando o arquivo é rodado direto (não quando é importado)
if __name__ == "__main__":
    raise SystemExit(main())

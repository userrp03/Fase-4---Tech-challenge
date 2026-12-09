"""CLI: verify the Azure credentials in ``.env``.

    python -m medmonitor.interfaces.cli.check_azure

Exit code: 0 = every service OK, 1 = at least one failed, 2 = something not configured.
"""

from __future__ import annotations

import httpx

from medmonitor.adapters.azure.health import CheckResult, run_checks
from medmonitor.config.settings import Settings, get_settings

_ICONS = {"ok": "[ OK ]", "not_configured": "[ -- ]", "failed": "[FAIL]"}


def exit_code(results: list[CheckResult]) -> int:
    """Map results to a process exit code (failures outrank missing configuration)."""
    if any(result.status == "failed" for result in results):
        return 1
    if any(result.status == "not_configured" for result in results):
        return 2
    return 0


def run(settings: Settings, client: httpx.Client) -> int:
    """Run the checks, print one line per service and return the exit code."""
    results = run_checks(settings, client)
    for result in results:
        print(f"{_ICONS[result.status]} {result.service}: {result.detail}")
    return exit_code(results)


def main() -> int:
    with httpx.Client(timeout=10.0) as client:
        return run(get_settings(), client)


if __name__ == "__main__":
    raise SystemExit(main())

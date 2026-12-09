from __future__ import annotations

import hashlib
from pathlib import Path

import httpx
import pytest

from medmonitor.interfaces.cli.download_data import main

pytestmark = pytest.mark.unit

_PREFIX = "/files/mimic-iv-demo/2.2/"


def _client(files: dict[str, bytes]) -> httpx.Client:
    manifest = "\n".join(f"{hashlib.sha256(d).hexdigest()}  {n}" for n, d in files.items())

    def handler(request: httpx.Request) -> httpx.Response:
        name = request.url.path.removeprefix(_PREFIX)
        if name == "SHA256SUMS.txt":
            return httpx.Response(200, text=manifest)
        return httpx.Response(200, content=files[name])

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_list_shows_catalog_without_network(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--list"]) == 0

    assert "mimic-iv-demo" in capsys.readouterr().out


def test_download_writes_under_data_dir_raw(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "datastore"))

    code = main(["mimic-iv-demo"], client=_client({"hosp/patients.csv": b"id\n1\n"}))

    assert code == 0
    target = tmp_path / "datastore" / "raw" / "mimic-iv-demo" / "hosp" / "patients.csv"
    assert target.read_bytes() == b"id\n1\n"
    assert "1 downloaded" in capsys.readouterr().out

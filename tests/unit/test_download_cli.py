# permite usar tipos como "str | None" sem problemas de ordem de definição
from __future__ import annotations

# hashlib: calcula o SHA-256
import hashlib

# Path: representa caminhos de pasta/arquivo de forma segura
from pathlib import Path

# httpx: biblioteca para fazer chamadas HTTP
import httpx

# pytest: framework de testes
import pytest

from medmonitor.interfaces.cli.download_data import main

# marca todos os testes deste arquivo como "unit"
pytestmark = pytest.mark.unit

# começo do caminho dos arquivos do dataset no servidor falso
_PREFIX = "/files/mimic-iv-demo/2.2/"


def _client(files: dict[str, bytes]) -> httpx.Client:
    # monta o manifesto com o SHA-256 de cada arquivo
    manifest = "\n".join(f"{hashlib.sha256(d).hexdigest()}  {n}" for n, d in files.items())

    def handler(request: httpx.Request) -> httpx.Response:
        # tira o começo do caminho para sobrar só o nome do arquivo
        name = request.url.path.removeprefix(_PREFIX)
        # pediram o manifesto
        if name == "SHA256SUMS.txt":
            return httpx.Response(200, text=manifest)
        # pediram um arquivo: devolve o conteúdo
        return httpx.Response(200, content=files[name])

    # servidor falso: não usa a internet
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_list_shows_catalog_without_network(capsys: pytest.CaptureFixture[str]) -> None:
    # --list termina com código 0 sem precisar de internet
    assert main(["--list"]) == 0

    # capsys captura o que foi impresso: o dataset deve aparecer
    assert "mimic-iv-demo" in capsys.readouterr().out


def test_download_writes_under_data_dir_raw(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # muda a pasta de dados para uma pasta temporária
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "datastore"))

    code = main(["mimic-iv-demo"], client=_client({"hosp/patients.csv": b"id\n1\n"}))

    assert code == 0
    # o arquivo deve ficar em <data_dir>/raw/<dataset>/...
    target = tmp_path / "datastore" / "raw" / "mimic-iv-demo" / "hosp" / "patients.csv"
    assert target.read_bytes() == b"id\n1\n"
    # a mensagem final conta 1 arquivo baixado
    assert "1 downloaded" in capsys.readouterr().out

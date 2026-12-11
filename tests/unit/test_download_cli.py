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


def _client(files: dict[str, bytes], prefix: str = _PREFIX) -> httpx.Client:
    # monta o manifesto com o SHA-256 de cada arquivo
    manifest = "\n".join(f"{hashlib.sha256(d).hexdigest()}  {n}" for n, d in files.items())

    def handler(request: httpx.Request) -> httpx.Response:
        # tira o começo do caminho para sobrar só o nome do arquivo
        name = request.url.path.removeprefix(prefix)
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


# começo do caminho do dataset de movimento no servidor falso
_WEARABLE_PREFIX = "/files/wearable-exercise-frailty/1.0.0/"


def _wearable_files() -> dict[str, bytes]:
    # 10 registros de acelerômetro (3 arquivos cada), 1 de ECG e 1 arquivo na raiz
    files = {"subject-info.csv": b"id\n"}
    for number in range(10):
        for extension in ("dat", "hea", "atr"):
            files[f"acc/{number:03d}_1_acc.{extension}"] = b"x"
    files["ecg/000_1_ecg.dat"] = b"e"
    return files


def _downloaded(capsys: pytest.CaptureFixture[str]) -> list[str]:
    # nomes dos arquivos que o comando informou ter baixado
    lines = capsys.readouterr().out.splitlines()
    return [line.split("] ", 1)[1] for line in lines if line.startswith("  [")]


def test_wearable_default_is_the_small_subset(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("DATA_DIR", str(tmp_path))

    code = main(["wearable-exercise-frailty"], client=_client(_wearable_files(), _WEARABLE_PREFIX))

    names = _downloaded(capsys)
    assert code == 0
    # padrão: só acc/, 8 registros x 3 arquivos, mais o arquivo da raiz
    assert sum(name.startswith("acc/") for name in names) == 24
    assert "subject-info.csv" in names
    assert not any(name.startswith("ecg/") for name in names)


def test_wearable_full_downloads_everything(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("DATA_DIR", str(tmp_path))

    main(
        ["wearable-exercise-frailty", "--full"],
        client=_client(_wearable_files(), _WEARABLE_PREFIX),
    )

    # --full: os 10 registros de acc (30 arquivos), o ecg e o da raiz
    assert len(_downloaded(capsys)) == 32


def test_explicit_options_replace_the_default_subset(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("DATA_DIR", str(tmp_path))

    main(
        ["wearable-exercise-frailty", "--only", "ecg/"],
        client=_client(_wearable_files(), _WEARABLE_PREFIX),
    )

    # pediu ecg/: o padrão (acc/ + limite de 8) é ignorado
    assert sorted(_downloaded(capsys)) == ["ecg/000_1_ecg.dat", "subject-info.csv"]


def test_filter_that_matches_nothing_exits_with_code_2(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("DATA_DIR", str(tmp_path))

    code = main(
        ["wearable-exercise-frailty", "--only", "nada/"],
        client=_client(_wearable_files(), _WEARABLE_PREFIX),
    )

    assert code == 2
    assert "Error" in capsys.readouterr().out

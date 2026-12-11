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

from medmonitor.adapters.datasets.catalog import CATALOG, DatasetSpec
from medmonitor.adapters.datasets.downloader import (
    ChecksumError,
    NoMatchError,
    UnsafePathError,
    download_dataset,
    parse_sha256sums,
    select_entries,
    sha256_of,
)

# marca todos os testes deste arquivo como "unit"
pytestmark = pytest.mark.unit

# endereço falso usado nos testes
BASE = "https://example.org/files/demo/1.0/"
# dataset de mentira para testar o download
SPEC = DatasetSpec("demo", "Demo", BASE, "CC0", "tests")


def _sha(data: bytes) -> str:
    # SHA-256 em hexadecimal dos bytes recebidos
    return hashlib.sha256(data).hexdigest()


def _server(files: dict[str, bytes], manifest: str | None = None) -> httpx.Client:
    # se não passaram um manifesto, monta um certo a partir dos arquivos
    manifest_text = manifest or "\n".join(f"{_sha(data)}  {name}" for name, data in files.items())

    def handler(request: httpx.Request) -> httpx.Response:
        # tira o começo do caminho para sobrar só o nome do arquivo
        path = request.url.path.removeprefix("/files/demo/1.0/")
        # pediram o manifesto
        if path == "SHA256SUMS.txt":
            return httpx.Response(200, text=manifest_text)
        # pediram um arquivo que existe
        if path in files:
            return httpx.Response(200, content=files[path])
        # qualquer outra coisa não existe
        return httpx.Response(404)

    # servidor falso: não usa a internet
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_parse_sha256sums_handles_comments_blanks_and_binary_marker() -> None:
    digest = "a" * 64
    # texto com comentário, linha vazia, SHA em maiúsculas e o '*' de modo binário
    text = f"# comment\n\n{digest}  hosp/a.csv\n{digest.upper()} *icu/b.csv\n"

    assert parse_sha256sums(text) == {"hosp/a.csv": digest, "icu/b.csv": digest}


def test_parse_sha256sums_rejects_malformed_line() -> None:
    # linha sem SHA-256 válido deve dar erro
    with pytest.raises(ValueError, match="malformed"):
        parse_sha256sums("not-a-digest  file.csv")


def test_downloads_files_into_nested_folders(tmp_path: Path) -> None:
    files = {"README.txt": b"hello", "icu/chartevents.csv": b"a,b\n1,2\n"}

    report = download_dataset(SPEC, tmp_path, _server(files))

    # baixou todos os arquivos
    assert set(report.downloaded) == set(files)
    # o arquivo da subpasta foi criado com o conteúdo certo
    assert (tmp_path / "icu" / "chartevents.csv").read_bytes() == files["icu/chartevents.csv"]
    # não sobrou nenhum arquivo temporário
    assert not list(tmp_path.rglob("*.part"))


def test_second_run_skips_files_that_are_up_to_date(tmp_path: Path) -> None:
    files = {"a.txt": b"one", "b.txt": b"two"}
    # primeira vez: baixa tudo
    download_dataset(SPEC, tmp_path, _server(files))

    # segunda vez: não deve baixar nada de novo
    report = download_dataset(SPEC, tmp_path, _server(files))

    assert report.downloaded == ()
    assert set(report.skipped) == set(files)


def test_corrupted_local_file_is_downloaded_again(tmp_path: Path) -> None:
    files = {"a.txt": b"good"}
    download_dataset(SPEC, tmp_path, _server(files))
    # estraga o arquivo para simular corrupção
    (tmp_path / "a.txt").write_bytes(b"corrupted")

    report = download_dataset(SPEC, tmp_path, _server(files))

    # o arquivo estragado foi baixado de novo e voltou ao conteúdo certo
    assert report.downloaded == ("a.txt",)
    assert (tmp_path / "a.txt").read_bytes() == b"good"


def test_force_redownloads_everything(tmp_path: Path) -> None:
    files = {"a.txt": b"x"}
    download_dataset(SPEC, tmp_path, _server(files))

    # force=True baixa de novo mesmo com o arquivo certo
    report = download_dataset(SPEC, tmp_path, _server(files), force=True)

    assert report.downloaded == ("a.txt",)


def test_checksum_mismatch_raises_and_leaves_no_file(tmp_path: Path) -> None:
    # manifesto com um SHA-256 que não bate com o arquivo
    manifest = f"{'0' * 64}  a.txt"

    with pytest.raises(ChecksumError):
        download_dataset(SPEC, tmp_path, _server({"a.txt": b"real"}, manifest))

    # nem o arquivo final nem o temporário podem ficar no disco
    assert not (tmp_path / "a.txt").exists()
    assert not list(tmp_path.rglob("*.part"))


def test_path_traversal_in_manifest_is_rejected(tmp_path: Path) -> None:
    destination = tmp_path / "dest"
    # o manifesto tenta gravar fora da pasta de destino usando ".."
    manifest = f"{_sha(b'x')}  ../escaped.txt"

    with pytest.raises(UnsafePathError):
        download_dataset(SPEC, destination, _server({}, manifest))

    # nada foi gravado fora da pasta
    assert not (tmp_path / "escaped.txt").exists()


def test_http_error_propagates(tmp_path: Path) -> None:
    # o manifesto lista um arquivo que o servidor não tem (404)
    manifest = f"{_sha(b'x')}  missing.txt"

    # o erro HTTP não pode ser escondido
    with pytest.raises(httpx.HTTPStatusError):
        download_dataset(SPEC, tmp_path, _server({}, manifest))


def test_progress_callback_receives_each_action(tmp_path: Path) -> None:
    # guarda cada aviso de progresso recebido
    events: list[tuple[str, str]] = []

    download_dataset(
        SPEC, tmp_path, _server({"a.txt": b"x"}), on_file=lambda n, a: events.append((n, a))
    )

    assert events == [("a.txt", "download")]


def test_sha256_of_matches_hashlib(tmp_path: Path) -> None:
    path = tmp_path / "f.bin"
    # arquivo grande o bastante para ser lido em mais de um pedaço
    path.write_bytes(b"abc" * 100_000)

    # o resultado deve ser igual ao do hashlib direto
    assert sha256_of(path) == _sha(b"abc" * 100_000)


# manifesto de exemplo: 2 pastas, 3 arquivos por registro, e arquivos na raiz
_ENTRIES = {
    "LICENSE.txt": "0" * 64,
    "subject-info.csv": "1" * 64,
    "acc/001_1_acc.dat": "2" * 64,
    "acc/001_1_acc.hea": "3" * 64,
    "acc/001_1_acc.atr": "4" * 64,
    "acc/012_1_acc.dat": "5" * 64,
    "acc/012_1_acc.hea": "6" * 64,
    "ecg/001_1_ecg.dat": "7" * 64,
}


def test_select_entries_without_filters_keeps_everything() -> None:
    assert select_entries(_ENTRIES) == _ENTRIES


def test_select_entries_only_keeps_matching_folder_and_root_files() -> None:
    selected = select_entries(_ENTRIES, only=["acc/"])

    # a pasta ecg/ saiu; os arquivos da raiz continuam
    assert "ecg/001_1_ecg.dat" not in selected
    assert {"LICENSE.txt", "subject-info.csv"} <= set(selected)
    assert sum(name.startswith("acc/") for name in selected) == 5


def test_select_entries_limit_keeps_first_records_with_all_their_files() -> None:
    selected = select_entries(_ENTRIES, only=["acc/"], limit_records=1)

    # o registro 001_1 vem inteiro (3 arquivos); o 012_1 fica de fora
    acc_files = sorted(name for name in selected if name.startswith("acc/"))
    assert acc_files == ["acc/001_1_acc.atr", "acc/001_1_acc.dat", "acc/001_1_acc.hea"]
    assert "LICENSE.txt" in selected


def test_select_entries_rejects_filter_that_matches_nothing() -> None:
    # prefixo digitado errado: melhor avisar do que baixar só os arquivos da raiz
    with pytest.raises(NoMatchError):
        select_entries(_ENTRIES, only=["accel/"])


def test_download_with_filters_fetches_only_selected_files(tmp_path: Path) -> None:
    files = {"README.txt": b"r", "acc/a_1.dat": b"1", "acc/b_1.dat": b"2", "ecg/a_1.dat": b"3"}

    report = download_dataset(SPEC, tmp_path, _server(files), only=["acc/"], limit_records=1)

    assert set(report.downloaded) == {"README.txt", "acc/a_1.dat"}
    assert not (tmp_path / "ecg").exists()


def test_skip_files_are_never_downloaded_but_others_are_still_verified(tmp_path: Path) -> None:
    # LICENSE.txt chega vazio do servidor (SHA-256 do manifesto não bate): está em skip_files
    spec = DatasetSpec("demo", "Demo", BASE, "CC0", "tests", skip_files=("LICENSE.txt",))
    manifest = f"{_sha(b'real license')}  LICENSE.txt\n{_sha(b'data')}  a.txt"
    server = _server({"LICENSE.txt": b"", "a.txt": b"data"}, manifest)

    report = download_dataset(spec, tmp_path, server)

    assert report.downloaded == ("a.txt",)
    assert not (tmp_path / "LICENSE.txt").exists()


def test_catalog_entries_are_well_formed() -> None:
    for name, spec in CATALOG.items():
        # a chave do dicionário é igual ao nome do dataset
        assert spec.name == name
        # o endereço é seguro e termina com "/"
        assert spec.base_url.startswith("https://")
        assert spec.base_url.endswith("/")
        # o endereço do manifesto é o base + nome do arquivo
        assert spec.manifest_url == f"{spec.base_url}SHA256SUMS.txt"
        # os prefixos padrão são pastas (terminam com "/") e o limite, se existir, é positivo
        assert all(prefix.endswith("/") for prefix in spec.default_only)
        assert spec.default_limit_records is None or spec.default_limit_records > 0

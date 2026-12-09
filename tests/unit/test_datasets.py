from __future__ import annotations

import hashlib
from pathlib import Path

import httpx
import pytest

from medmonitor.adapters.datasets.catalog import CATALOG, DatasetSpec
from medmonitor.adapters.datasets.downloader import (
    ChecksumError,
    UnsafePathError,
    download_dataset,
    parse_sha256sums,
    sha256_of,
)

pytestmark = pytest.mark.unit

BASE = "https://example.org/files/demo/1.0/"
SPEC = DatasetSpec("demo", "Demo", BASE, "CC0", "tests")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _server(files: dict[str, bytes], manifest: str | None = None) -> httpx.Client:
    manifest_text = manifest or "\n".join(f"{_sha(data)}  {name}" for name, data in files.items())

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path.removeprefix("/files/demo/1.0/")
        if path == "SHA256SUMS.txt":
            return httpx.Response(200, text=manifest_text)
        if path in files:
            return httpx.Response(200, content=files[path])
        return httpx.Response(404)

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_parse_sha256sums_handles_comments_blanks_and_binary_marker() -> None:
    digest = "a" * 64
    text = f"# comment\n\n{digest}  hosp/a.csv\n{digest.upper()} *icu/b.csv\n"

    assert parse_sha256sums(text) == {"hosp/a.csv": digest, "icu/b.csv": digest}


def test_parse_sha256sums_rejects_malformed_line() -> None:
    with pytest.raises(ValueError, match="malformed"):
        parse_sha256sums("not-a-digest  file.csv")


def test_downloads_files_into_nested_folders(tmp_path: Path) -> None:
    files = {"README.txt": b"hello", "icu/chartevents.csv": b"a,b\n1,2\n"}

    report = download_dataset(SPEC, tmp_path, _server(files))

    assert set(report.downloaded) == set(files)
    assert (tmp_path / "icu" / "chartevents.csv").read_bytes() == files["icu/chartevents.csv"]
    assert not list(tmp_path.rglob("*.part"))


def test_second_run_skips_files_that_are_up_to_date(tmp_path: Path) -> None:
    files = {"a.txt": b"one", "b.txt": b"two"}
    download_dataset(SPEC, tmp_path, _server(files))

    report = download_dataset(SPEC, tmp_path, _server(files))

    assert report.downloaded == ()
    assert set(report.skipped) == set(files)


def test_corrupted_local_file_is_downloaded_again(tmp_path: Path) -> None:
    files = {"a.txt": b"good"}
    download_dataset(SPEC, tmp_path, _server(files))
    (tmp_path / "a.txt").write_bytes(b"corrupted")

    report = download_dataset(SPEC, tmp_path, _server(files))

    assert report.downloaded == ("a.txt",)
    assert (tmp_path / "a.txt").read_bytes() == b"good"


def test_force_redownloads_everything(tmp_path: Path) -> None:
    files = {"a.txt": b"x"}
    download_dataset(SPEC, tmp_path, _server(files))

    report = download_dataset(SPEC, tmp_path, _server(files), force=True)

    assert report.downloaded == ("a.txt",)


def test_checksum_mismatch_raises_and_leaves_no_file(tmp_path: Path) -> None:
    manifest = f"{'0' * 64}  a.txt"

    with pytest.raises(ChecksumError):
        download_dataset(SPEC, tmp_path, _server({"a.txt": b"real"}, manifest))

    assert not (tmp_path / "a.txt").exists()
    assert not list(tmp_path.rglob("*.part"))


def test_path_traversal_in_manifest_is_rejected(tmp_path: Path) -> None:
    destination = tmp_path / "dest"
    manifest = f"{_sha(b'x')}  ../escaped.txt"

    with pytest.raises(UnsafePathError):
        download_dataset(SPEC, destination, _server({}, manifest))

    assert not (tmp_path / "escaped.txt").exists()


def test_http_error_propagates(tmp_path: Path) -> None:
    manifest = f"{_sha(b'x')}  missing.txt"

    with pytest.raises(httpx.HTTPStatusError):
        download_dataset(SPEC, tmp_path, _server({}, manifest))


def test_progress_callback_receives_each_action(tmp_path: Path) -> None:
    events: list[tuple[str, str]] = []

    download_dataset(
        SPEC, tmp_path, _server({"a.txt": b"x"}), on_file=lambda n, a: events.append((n, a))
    )

    assert events == [("a.txt", "download")]


def test_sha256_of_matches_hashlib(tmp_path: Path) -> None:
    path = tmp_path / "f.bin"
    path.write_bytes(b"abc" * 100_000)

    assert sha256_of(path) == _sha(b"abc" * 100_000)


def test_catalog_entries_are_well_formed() -> None:
    for name, spec in CATALOG.items():
        assert spec.name == name
        assert spec.base_url.startswith("https://")
        assert spec.base_url.endswith("/")
        assert spec.manifest_url == f"{spec.base_url}SHA256SUMS.txt"

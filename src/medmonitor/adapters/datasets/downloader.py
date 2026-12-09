"""Checksum-verified, resumable-by-skipping dataset download.

PhysioNet publishes a ``SHA256SUMS.txt`` manifest next to every dataset. We download the
manifest first, then every file in it, verifying each digest before the file is moved to
its final place. Files that already exist with the right digest are skipped.
"""

from __future__ import annotations

import hashlib
import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import httpx

from medmonitor.adapters.datasets.catalog import DatasetSpec

_CHUNK_SIZE = 1024 * 256
_SHA256_HEX_LENGTH = 64


class ChecksumError(RuntimeError):
    """A downloaded file does not match the digest published in the manifest."""


class UnsafePathError(ValueError):
    """The manifest points outside the destination directory (path traversal)."""


@dataclass(frozen=True, slots=True)
class DownloadReport:
    """Which files were fetched and which were already up to date."""

    downloaded: tuple[str, ...]
    skipped: tuple[str, ...]


def parse_sha256sums(text: str) -> dict[str, str]:
    """Parse ``<sha256>  <relative/path>`` lines (the ``sha256sum`` output format)."""
    entries: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        digest, _, name = line.partition(" ")
        name = name.strip().removeprefix("*")  # '*' marks binary mode in sha256sum
        if len(digest) != _SHA256_HEX_LENGTH or not name:
            msg = f"malformed checksum line: {line!r}"
            raise ValueError(msg)
        entries[name] = digest.lower()
    return entries


def sha256_of(path: Path) -> str:
    """SHA-256 of a file, read in chunks."""
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(_CHUNK_SIZE):
            hasher.update(chunk)
    return hasher.hexdigest()


def _safe_target(destination: Path, relative_name: str) -> Path:
    root = destination.resolve()
    target = (root / relative_name).resolve()
    if not target.is_relative_to(root):
        msg = f"manifest entry escapes the destination directory: {relative_name!r}"
        raise UnsafePathError(msg)
    return target


def _download_file(client: httpx.Client, url: str, target: Path, expected_sha256: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(f"{target.name}.part")
    hasher = hashlib.sha256()
    try:
        with client.stream("GET", url) as response, partial.open("wb") as handle:
            response.raise_for_status()
            for chunk in response.iter_bytes(_CHUNK_SIZE):
                hasher.update(chunk)
                handle.write(chunk)
        if hasher.hexdigest() != expected_sha256:
            msg = f"checksum mismatch for {target.name}"
            raise ChecksumError(msg)
        os.replace(partial, target)
    finally:
        partial.unlink(missing_ok=True)


def download_dataset(
    spec: DatasetSpec,
    destination: Path,
    client: httpx.Client,
    *,
    force: bool = False,
    on_file: Callable[[str, str], None] | None = None,
) -> DownloadReport:
    """Download every file of ``spec`` into ``destination``.

    ``on_file(name, action)`` is called for each file with action ``"download"`` or
    ``"skip"`` so that callers can report progress.
    """
    manifest = client.get(spec.manifest_url)
    manifest.raise_for_status()
    entries = parse_sha256sums(manifest.text)

    downloaded: list[str] = []
    skipped: list[str] = []
    for name, digest in sorted(entries.items()):
        target = _safe_target(destination, name)
        if not force and target.is_file() and sha256_of(target) == digest:
            skipped.append(name)
            action = "skip"
        else:
            _download_file(client, f"{spec.base_url}{name}", target, digest)
            downloaded.append(name)
            action = "download"
        if on_file is not None:
            on_file(name, action)
    return DownloadReport(tuple(downloaded), tuple(skipped))

"""Download de datasets com verificação de checksum, pulando o que já foi baixado.

O PhysioNet publica um arquivo ``SHA256SUMS.txt`` junto de cada dataset. Primeiro baixamos
esse arquivo, depois cada arquivo da lista, conferindo o SHA-256 antes de colocar o arquivo
no lugar final. Arquivos que já existem com o SHA-256 certo são pulados.
"""

# permite usar tipos como "str | None" sem problemas de ordem de definição
from __future__ import annotations

# hashlib: calcula o SHA-256 dos arquivos
import hashlib

# os: usado para trocar o arquivo temporário pelo final
import os

# Callable: tipo de uma função recebida como parâmetro; Sequence: tipo de uma lista
from collections.abc import Callable, Sequence

# dataclass: cria classes simples só para guardar dados
from dataclasses import dataclass

# Path: representa caminhos de pasta/arquivo de forma segura
from pathlib import Path

# httpx: biblioteca para fazer chamadas HTTP
import httpx

from medmonitor.adapters.datasets.catalog import DatasetSpec

# tamanho do pedaço lido por vez (256 KB), para não carregar o arquivo inteiro na memória
_CHUNK_SIZE = 1024 * 256
# um SHA-256 em hexadecimal sempre tem 64 caracteres
_SHA256_HEX_LENGTH = 64


class ChecksumError(RuntimeError):
    """O arquivo baixado não bate com o SHA-256 publicado no manifesto."""


class UnsafePathError(ValueError):
    """O manifesto aponta para fora da pasta de destino (ataque de path traversal)."""


class NoMatchError(ValueError):
    """O filtro ``only`` não bate com nenhum arquivo do dataset (provável erro de digitação)."""


# frozen: não deixa alterar depois de criado; slots: usa menos memória
@dataclass(frozen=True, slots=True)
class DownloadReport:
    """Quais arquivos foram baixados e quais já estavam atualizados."""

    downloaded: tuple[str, ...]
    skipped: tuple[str, ...]


def parse_sha256sums(text: str) -> dict[str, str]:
    """Lê linhas no formato ``<sha256>  <caminho>`` (a saída do comando ``sha256sum``)."""
    # nome do arquivo -> SHA-256
    entries: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        # ignora linhas vazias e comentários
        if not line or line.startswith("#"):
            continue
        # separa no primeiro espaço: antes é o SHA-256, depois o nome
        digest, _, name = line.partition(" ")
        # o '*' no começo do nome indica modo binário no sha256sum, então tiramos
        name = name.strip().removeprefix("*")
        # linha com SHA-256 de tamanho errado ou sem nome está malformada
        if len(digest) != _SHA256_HEX_LENGTH or not name:
            msg = f"malformed checksum line: {line!r}"
            raise ValueError(msg)
        # guarda o SHA-256 em minúsculas para comparar sem erro
        entries[name] = digest.lower()
    return entries


def _record_of(name: str) -> str:
    # um "registro" agrupa os arquivos com o mesmo nome e extensões diferentes
    # (ex: acc/001_1_acc.dat, .hea e .atr formam o registro acc/001_1_acc)
    return name.rsplit(".", 1)[0]


def select_entries(
    entries: dict[str, str],
    only: Sequence[str] = (),
    limit_records: int | None = None,
) -> dict[str, str]:
    """Escolhe quais arquivos do manifesto serão baixados.

    - ``only``: prefixos de pasta (ex: ``"acc/"``); só arquivos dentro de pastas que comecem
      com algum deles são mantidos.
    - ``limit_records``: mantém só os N primeiros registros (em ordem alfabética).
    - Arquivos da raiz (README, LICENSE, tabelas pequenas) são sempre mantidos.
    """
    # arquivos da raiz não têm "/" no nome
    selected = {
        name: digest
        for name, digest in entries.items()
        if "/" not in name or not only or name.startswith(tuple(only))
    }
    # se pediu filtro e nenhuma pasta bateu, provavelmente digitou errado: avisa
    if only and not any("/" in name for name in selected):
        msg = f"no file in the dataset starts with any of {list(only)}"
        raise NoMatchError(msg)
    if limit_records is not None:
        # primeiros N registros, em ordem alfabética
        kept = sorted({_record_of(n) for n in selected if "/" in n})[:limit_records]
        selected = {
            name: digest
            for name, digest in selected.items()
            if "/" not in name or _record_of(name) in kept
        }
    return selected


def sha256_of(path: Path) -> str:
    """Calcula o SHA-256 de um arquivo, lendo por pedaços."""
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        # lê pedaço por pedaço até o arquivo acabar
        while chunk := handle.read(_CHUNK_SIZE):
            hasher.update(chunk)
    return hasher.hexdigest()


def _safe_target(destination: Path, relative_name: str) -> Path:
    # caminho absoluto da pasta de destino
    root = destination.resolve()
    # caminho final do arquivo, já resolvendo coisas como ".."
    target = (root / relative_name).resolve()
    # se o arquivo cair fora da pasta de destino, é perigoso: recusa
    if not target.is_relative_to(root):
        msg = f"manifest entry escapes the destination directory: {relative_name!r}"
        raise UnsafePathError(msg)
    return target


def _download_file(client: httpx.Client, url: str, target: Path, expected_sha256: str) -> None:
    # cria as pastas que faltam até o arquivo
    target.parent.mkdir(parents=True, exist_ok=True)
    # baixa para um arquivo temporário (.part), para não deixar arquivo pela metade no lugar final
    partial = target.with_name(f"{target.name}.part")
    hasher = hashlib.sha256()
    try:
        with client.stream("GET", url) as response, partial.open("wb") as handle:
            # se o servidor devolveu erro, para aqui
            response.raise_for_status()
            for chunk in response.iter_bytes(_CHUNK_SIZE):
                # vai calculando o SHA-256 enquanto grava
                hasher.update(chunk)
                handle.write(chunk)
        # se o SHA-256 não bate, o arquivo veio corrompido
        if hasher.hexdigest() != expected_sha256:
            msg = f"checksum mismatch for {target.name}"
            raise ChecksumError(msg)
        # tudo certo: troca o temporário pelo arquivo final
        os.replace(partial, target)
    finally:
        # apaga o temporário se sobrou (em caso de erro)
        partial.unlink(missing_ok=True)


def download_dataset(
    spec: DatasetSpec,
    destination: Path,
    client: httpx.Client,
    *,
    force: bool = False,
    only: Sequence[str] = (),
    limit_records: int | None = None,
    on_file: Callable[[str, str], None] | None = None,
) -> DownloadReport:
    """Baixa os arquivos de ``spec`` para ``destination`` (todos, ou só os escolhidos).

    ``only`` e ``limit_records`` restringem a seleção (veja ``select_entries``).
    ``on_file(nome, acao)`` é chamada para cada arquivo, com acao ``"download"`` ou
    ``"skip"``, para quem chamou poder mostrar o progresso.
    """
    # baixa a lista de arquivos com os SHA-256
    manifest = client.get(spec.manifest_url)
    manifest.raise_for_status()
    # aplica o filtro antes de baixar qualquer arquivo
    entries = select_entries(parse_sha256sums(manifest.text), only, limit_records)
    # tira os arquivos que o catálogo marcou como defeituosos no servidor
    entries = {name: digest for name, digest in entries.items() if name not in spec.skip_files}

    downloaded: list[str] = []
    skipped: list[str] = []
    # passa por todos os arquivos, em ordem alfabética
    for name, digest in sorted(entries.items()):
        # confere se o caminho é seguro antes de usar
        target = _safe_target(destination, name)
        # pula se o arquivo já existe com o SHA-256 certo (a não ser que force=True)
        if not force and target.is_file() and sha256_of(target) == digest:
            skipped.append(name)
            action = "skip"
        else:
            # senão, baixa o arquivo
            _download_file(client, f"{spec.base_url}{name}", target, digest)
            downloaded.append(name)
            action = "download"
        # avisa quem chamou do que foi feito, se pediu
        if on_file is not None:
            on_file(name, action)
    return DownloadReport(tuple(downloaded), tuple(skipped))

"""Utilitários de I/O, caminhos, escrita atômica e cache em disco."""
from __future__ import annotations
import csv
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Iterable

from .config import CACHE, REPORTS


def ensure_dirs() -> None:
    for caminho in (CACHE, REPORTS):
        caminho.mkdir(parents=True, exist_ok=True)


def save_json(caminho: Path, dados: Any) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_suffix(caminho.suffix + ".tmp")
    temporario.write_text(json.dumps(dados, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    os.replace(temporario, caminho)


def save_csv(caminho: Path, linhas: Iterable[dict[str, Any]], campos: list[str] | None = None) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    linhas = list(linhas)
    campos = campos or (list(linhas[0].keys()) if linhas else [])
    temporario = caminho.with_suffix(caminho.suffix + ".tmp")
    with temporario.open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=campos)
        escritor.writeheader()
        escritor.writerows(linhas)
    os.replace(temporario, caminho)


def save_markdown(caminho: Path, texto: str) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_suffix(caminho.suffix + ".tmp")
    temporario.write_text(texto, encoding="utf-8")
    os.replace(temporario, caminho)


def file_sha256(caminho: Path) -> str:
    digest = hashlib.sha256()
    with caminho.open("rb") as arquivo:
        for bloco in iter(lambda: arquivo.read(65536), b""):
            digest.update(bloco)
    return digest.hexdigest()


class DiskCache:
    def __init__(self, diretorio: Path = CACHE) -> None:
        self.diretorio = diretorio
        self.diretorio.mkdir(parents=True, exist_ok=True)

    def _arquivo(self, chave: str) -> Path:
        nome = hashlib.sha256(chave.encode("utf-8")).hexdigest() + ".json"
        return self.diretorio / nome

    def obter(self, chave: str) -> Any:
        caminho = self._arquivo(chave)
        return json.loads(caminho.read_text(encoding="utf-8")) if caminho.exists() else None

    def salvar(self, chave: str, dados: Any) -> None:
        save_json(self._arquivo(chave), dados)

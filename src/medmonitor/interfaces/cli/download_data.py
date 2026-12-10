"""Comando para baixar um dataset público para ``<DATA_DIR>/raw/<dataset>``.

python -m medmonitor.interfaces.cli.download_data --list
python -m medmonitor.interfaces.cli.download_data mimic-iv-demo
"""

# permite usar tipos como "str | None" sem problemas de ordem de definição
from __future__ import annotations

# argparse: lê os argumentos digitados no terminal
import argparse

# Sequence: tipo de uma lista de argumentos
from collections.abc import Sequence

# httpx: biblioteca para fazer chamadas HTTP
import httpx

from medmonitor.adapters.datasets.catalog import CATALOG
from medmonitor.adapters.datasets.downloader import download_dataset
from medmonitor.config.settings import get_settings


def _build_parser() -> argparse.ArgumentParser:
    # define quais argumentos o comando aceita
    parser = argparse.ArgumentParser(description="Download the project's public datasets.")
    # nome do dataset (opcional); só aceita nomes que estão no catálogo
    parser.add_argument("dataset", nargs="?", choices=sorted(CATALOG), help="dataset to download")
    # --list: só mostra os datasets disponíveis
    parser.add_argument("--list", action="store_true", help="list available datasets and exit")
    # --force: baixa de novo mesmo que o arquivo já exista
    parser.add_argument("--force", action="store_true", help="download again even if present")
    return parser


def main(argv: Sequence[str] | None = None, *, client: httpx.Client | None = None) -> int:
    """Ponto de entrada. O ``client`` pode ser passado (nos testes); senão cria um de verdade."""
    parser = _build_parser()
    # lê os argumentos digitados
    args = parser.parse_args(argv)

    # sem dataset (ou com --list): mostra a lista e termina
    if args.list or args.dataset is None:
        for spec in CATALOG.values():
            print(f"{spec.name}\n  {spec.title}\n  license: {spec.license}\n  use: {spec.used_for}")
        return 0

    # pega os dados do dataset escolhido
    spec = CATALOG[args.dataset]
    # pasta de destino: <data_dir>/raw/<nome do dataset>
    destination = get_settings().data_dir / "raw" / spec.name
    print(f"Downloading {spec.name} -> {destination}")

    # usa o cliente recebido ou cria um (aceita redirecionamentos e espera até 60 segundos)
    http = client or httpx.Client(timeout=60.0, follow_redirects=True)
    try:
        report = download_dataset(
            spec,
            destination,
            http,
            force=args.force,
            # mostra uma linha para cada arquivo
            on_file=lambda name, action: print(f"  [{action:>8}] {name}"),
        )
    finally:
        # só fecha o cliente se fomos nós que criamos
        if client is None:
            http.close()
    print(f"Done: {len(report.downloaded)} downloaded, {len(report.skipped)} already up to date.")
    return 0


# só executa quando o arquivo é rodado direto (não quando é importado)
if __name__ == "__main__":
    raise SystemExit(main())

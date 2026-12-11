"""Comando para baixar um dataset público para ``<DATA_DIR>/raw/<dataset>``.

python -m medmonitor.interfaces.cli.download_data --list
python -m medmonitor.interfaces.cli.download_data mimic-iv-demo
python -m medmonitor.interfaces.cli.download_data wearable-exercise-frailty   # subconjunto
python -m medmonitor.interfaces.cli.download_data wearable-exercise-frailty --full
"""

# permite usar tipos como "str | None" sem problemas de ordem de definição
from __future__ import annotations

# argparse: lê os argumentos digitados no terminal
import argparse

# Sequence: tipo de uma lista de argumentos
from collections.abc import Sequence

# httpx: biblioteca para fazer chamadas HTTP
import httpx

from medmonitor.adapters.datasets.catalog import CATALOG, DatasetSpec
from medmonitor.adapters.datasets.downloader import NoMatchError, download_dataset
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
    # --full: ignora o subconjunto padrão do dataset e baixa tudo
    parser.add_argument("--full", action="store_true", help="download the whole dataset")
    # --only: baixa só as pastas que começam com esse texto (pode repetir)
    parser.add_argument("--only", action="append", metavar="PREFIX", help="only folders like acc/")
    # --limit-records: baixa só os N primeiros registros
    parser.add_argument("--limit-records", type=int, metavar="N", help="only the first N records")
    return parser


def _selection(args: argparse.Namespace, spec: DatasetSpec) -> tuple[tuple[str, ...], int | None]:
    """Decide o que baixar: o que foi pedido no comando ou, se nada foi pedido, o padrão."""
    # --full: tudo
    if args.full:
        return (), None
    # se pediu algo explicitamente, usa só o que foi pedido (o padrão do dataset é ignorado)
    if args.only or args.limit_records is not None:
        return tuple(args.only or ()), args.limit_records
    # senão, o subconjunto padrão do dataset
    return spec.default_only, spec.default_limit_records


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
    only, limit_records = _selection(args, spec)

    # usa o cliente recebido ou cria um (aceita redirecionamentos e espera até 60 segundos)
    http = client or httpx.Client(timeout=60.0, follow_redirects=True)
    try:
        report = download_dataset(
            spec,
            destination,
            http,
            force=args.force,
            only=only,
            limit_records=limit_records,
            # mostra uma linha para cada arquivo
            on_file=lambda name, action: print(f"  [{action:>8}] {name}"),
        )
    except NoMatchError as error:
        # filtro que não bate com nada: mostra o motivo e sai com código 2
        print(f"Error: {error}")
        return 2
    finally:
        # só fecha o cliente se fomos nós que criamos
        if client is None:
            http.close()
    print(f"Done: {len(report.downloaded)} downloaded, {len(report.skipped)} already up to date.")
    return 0


# só executa quando o arquivo é rodado direto (não quando é importado)
if __name__ == "__main__":
    raise SystemExit(main())

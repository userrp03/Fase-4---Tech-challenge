"""CLI: download a public dataset into ``<DATA_DIR>/raw/<dataset>``.

python -m medmonitor.interfaces.cli.download_data --list
python -m medmonitor.interfaces.cli.download_data mimic-iv-demo
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence

import httpx

from medmonitor.adapters.datasets.catalog import CATALOG
from medmonitor.adapters.datasets.downloader import download_dataset
from medmonitor.config.settings import get_settings


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Download the project's public datasets.")
    parser.add_argument("dataset", nargs="?", choices=sorted(CATALOG), help="dataset to download")
    parser.add_argument("--list", action="store_true", help="list available datasets and exit")
    parser.add_argument("--force", action="store_true", help="download again even if present")
    return parser


def main(argv: Sequence[str] | None = None, *, client: httpx.Client | None = None) -> int:
    """Entry point. ``client`` can be injected (tests); by default a real one is created."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.list or args.dataset is None:
        for spec in CATALOG.values():
            print(f"{spec.name}\n  {spec.title}\n  license: {spec.license}\n  use: {spec.used_for}")
        return 0

    spec = CATALOG[args.dataset]
    destination = get_settings().data_dir / "raw" / spec.name
    print(f"Downloading {spec.name} -> {destination}")

    http = client or httpx.Client(timeout=60.0, follow_redirects=True)
    try:
        report = download_dataset(
            spec,
            destination,
            http,
            force=args.force,
            on_file=lambda name, action: print(f"  [{action:>8}] {name}"),
        )
    finally:
        if client is None:
            http.close()
    print(f"Done: {len(report.downloaded)} downloaded, {len(report.skipped)} already up to date.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

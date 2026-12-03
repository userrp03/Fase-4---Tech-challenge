"""Consolidação em JSON e Markdown dos resultados de áudio."""
from dataclasses import asdict
from pathlib import Path
from src.common.io_utils import save_json, save_markdown


def gerar(nome: str, dados: dict, diretorio: Path) -> None:
    diretorio.mkdir(parents=True, exist_ok=True)
    save_json(diretorio / f"{nome}.json", dados)
    linhas = [f"# Áudio — {nome}", "", f"Provedor: **{dados['provider']}**", "", "## Features", ""]
    for chave, valor in dados["features"].items():
        linhas.append(f"- {chave}: {valor}")
    linhas += ["", "## Hipóteses", ""]
    for hipotese in dados["hipoteses"]:
        linhas.append(f"- {hipotese['nome']}: {hipotese['score']}")
    save_markdown(diretorio / f"{nome}.md", "\n".join(linhas))

"""Relatórios de análise de vídeo."""
from dataclasses import asdict
from pathlib import Path
from src.common.io_utils import save_json, save_markdown


def gerar(eventos: list, diretorio: Path) -> None:
    diretorio.mkdir(parents=True, exist_ok=True)
    save_json(diretorio / "eventos.json", [asdict(e) for e in eventos])
    linhas = ["# Análise de vídeo", "", "|Tipo|Instante|Métrica|Nível|Evidência|", "|---|---|---|---|---|"]
    for evento in eventos:
        metrica = "; ".join(evento.evidencias)
        linhas.append(f"|{evento.tipo}|{evento.timestamp}|{metrica}|{evento.nivel}|{metrica}|")
    save_markdown(diretorio / "relatorio.md", "\n".join(linhas))

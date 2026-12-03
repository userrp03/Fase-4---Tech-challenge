"""Apresentação dos relatórios individuais de risco multimodal."""
from __future__ import annotations
from dataclasses import asdict
from pathlib import Path
from src.common.io_utils import save_json, save_markdown
from .fusion_engine import RiscoFuso


def gerar_relatorio(paciente: str, risco: RiscoFuso, diretorio: Path) -> None:
    save_json(diretorio / f"{paciente}.json", asdict(risco))
    linhas = [f"# Relatório de risco — {paciente}", "", f"- Risco consolidado: **{risco.risco:.3f}**", f"- Nível: **{risco.nivel}**", "", "## Contribuições", "", "|Modalidade|Score|Confiança|Peso efetivo|Evidências|", "|---|---:|---:|---:|---|"]
    for item in risco.contribuicoes:
        linhas.append(f"|{item.modalidade}|{item.score:.3f}|{item.confianca:.3f}|{item.peso_efetivo:.3f}|{' ; '.join(item.evidencias)}|")
    linhas += ["", "## Ausentes", ", ".join(risco.ausentes) if risco.ausentes else "Nenhuma", "", "## Divergência", risco.divergencia]
    save_markdown(diretorio / f"{paciente}.md", "\n".join(linhas))

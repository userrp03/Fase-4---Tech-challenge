"""Classificação textual de evolução clínica com negação."""
from __future__ import annotations
from dataclasses import dataclass
import pandas as pd


@dataclass
class AchadoTexto:
    modalidade: str
    score: float
    confianca: float
    nivel: str
    evidencias: list[str]
    timestamp: str
    paciente: str
    tipo: str


def _negado(texto: str, termo: str) -> bool:
    tokens = texto.lower().replace(".", " ").split()
    posicoes = [i for i, token in enumerate(tokens) if termo in token]
    return any("nega" in tokens[max(0, i - 4):i] for i in posicoes)


def analisar(dados: pd.DataFrame) -> list[AchadoTexto]:
    achados = []
    piora = ("piora", "dispneia", "deterioracao", "descompensação")
    melhora = ("melhora", "estável", "estavel")
    if dados.empty:
        return achados
    for _, linha in dados.iterrows():
        texto = str(linha["texto"]).lower()
        tendencia = "melhora" if any(t in texto for t in melhora) else ("piora" if any(t in texto for t in piora) else "estavel")
        termos = [t for t in piora if t in texto and not _negado(texto, t)]
        score = 0.85 if termos and tendencia == "piora" else (0.55 if termos else 0.1)
        nivel = "ALERTA" if score >= 0.75 else ("INFO" if score < 0.5 else "ATENCAO")
        achados.append(AchadoTexto("texto", score, 0.8, nivel, [f"Tendência {tendencia}; termos={','.join(termos) if termos else 'nenhum'}"], linha["timestamp"].isoformat(), linha["paciente"], "deterioracao_textual" if termos else "evolucao_textual"))
    return achados

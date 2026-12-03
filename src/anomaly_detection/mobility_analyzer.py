"""Detecção de perda de deambulação por baseline individual."""
from __future__ import annotations
from dataclasses import dataclass
import pandas as pd


@dataclass
class AchadoMobilidade:
    modalidade: str
    score: float
    confianca: float
    nivel: str
    evidencias: list[str]
    timestamp: str
    paciente: str
    tipo: str


def analisar(dados: pd.DataFrame) -> list[AchadoMobilidade]:
    achados = []
    if dados.empty:
        return achados
    for paciente, grupo in dados.groupby("paciente"):
        grupo = grupo.sort_values("timestamp")
        baseline_passos = grupo["passos"].iloc[:2].median()
        for _, linha in grupo.iterrows():
            evidencias = []
            score = 0.0
            if linha["passos"] < baseline_passos * 0.5:
                evidencias.append(f"Queda de passos de {baseline_passos:g} para {linha['passos']:g}")
                score = max(score, 0.85)
            if linha["tempo_fora_leito_min"] < 30:
                evidencias.append("Tempo fora do leito abaixo de 30 minutos")
                score = max(score, 0.7)
            if linha["velocidade_marcha"] < 0.5:
                evidencias.append("Velocidade de marcha abaixo de 0,5 m/s")
                score = max(score, 0.75)
            if evidencias:
                achados.append(AchadoMobilidade("mobilidade", score, 0.9, "ALERTA", evidencias, linha["timestamp"].isoformat(), paciente, "deterioracao_mobilidade"))
    return achados

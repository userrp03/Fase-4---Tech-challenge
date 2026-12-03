"""Detectores de sinais vitais com contrato comum."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any
import pandas as pd
from sklearn.ensemble import IsolationForest

from .config import FRAÇÃO_TREINO, SEED_ISOLATION_FOREST, PISO_Z


@dataclass
class Detecao:
    modalidade: str
    score: float
    confianca: float
    nivel: str
    evidencias: list[str]
    timestamp: str
    paciente: str
    tipo: str


def nivel(score: float) -> str:
    if score >= 0.9: return "CRITICO"
    if score >= 0.75: return "ALERTA"
    if score >= 0.5: return "ATENCAO"
    return "INFO"


def detectar_zrobusto(dados: pd.DataFrame) -> list[Detecao]:
    achados = []
    for linha in dados.itertuples():
        valores = [getattr(linha, f"z_{c}") for c in ("fc", "pa_sistolica", "pa_diastolica", "spo2", "fr", "temperatura")]
        excecao = max(abs(v) for v in valores)
        if excecao >= PISO_Z:
            achados.append(Detecao("vitais", min(1.0, excecao / 8), 0.9, nivel(min(1.0, excecao / 8)), [f"Desvio robusto máximo por paciente: {excecao:.2f}"], linha.timestamp.isoformat(), linha.paciente, "deterioracao_vital"))
    return achados


def detectar_isolation_forest(dados: pd.DataFrame) -> list[Detecao]:
    achados = []
    colunas = [c for c in dados if c.startswith("z_")]
    for paciente, grupo in dados.groupby("paciente"):
        grupo = grupo.sort_values("timestamp")
        corte = max(1, int(len(grupo) * FRAÇÃO_TREINO))
        treino = grupo[colunas].iloc[:corte]
        # Treina só na fração inicial para evitar contaminação do holdout pelo próprio evento.
        modelo = IsolationForest(contamination=0.08, random_state=SEED_ISOLATION_FOREST).fit(treino)
        for _, linha in grupo.iloc[corte:].iterrows():
            bruto = modelo.decision_function(linha[colunas].to_frame().T)[0]
            score = min(1.0, max(0.0, (-bruto + 0.1) * 2))
            if score >= 0.55:
                achados.append(Detecao("vitais", score, 0.75, nivel(score), ["Isolation Forest isolou padrão multivariado fora da calibração inicial"], linha["timestamp"].isoformat(), paciente, "anomalia_multivariada"))
    return achados


def detectar_regras_seguras(dados: pd.DataFrame) -> list[Detecao]:
    achados = []
    pisos = {"spo2": 88, "fr": 30, "temperatura": 39.0}
    for linha in dados.itertuples():
        falhas = []
        if getattr(linha, "spo2") < pisos["spo2"]: falhas.append("SpO2 abaixo do piso de segurança")
        if getattr(linha, "fr") > pisos["fr"]: falhas.append("Frequência respiratória acima do piso de segurança")
        if getattr(linha, "temperatura") > pisos["temperatura"]: falhas.append("Temperatura acima do piso de segurança")
        if falhas:
            achados.append(Detecao("vitais", 1.0, 1.0, "CRITICO", falhas, linha.timestamp.isoformat(), linha.paciente, "piso_seguranca"))
    return achados

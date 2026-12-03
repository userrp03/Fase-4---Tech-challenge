"""Análise determinística de anomalias em prescrições."""
from __future__ import annotations
from dataclasses import dataclass
import pandas as pd


@dataclass
class AchadoPrescrição:
    modalidade: str
    score: float
    confianca: float
    nivel: str
    evidencias: list[str]
    timestamp: str
    paciente: str
    tipo: str


def analisar(dados: pd.DataFrame) -> list[AchadoPrescrição]:
    achados = []
    if dados.empty:
        return achados
    dados = dados.sort_values(["paciente", "timestamp"])
    interacoes = {frozenset(("heparina", "ibuprofeno")): "interação relevante entre anticoagulante e anti-inflamatório"}
    for paciente, grupo in dados.groupby("paciente"):
        anteriores = {}
        for _, linha in grupo.iterrows():
            evidencias = []
            tipo = None
            score = 0.0
            medicamento = str(linha["medicamento"]).lower()
            dose = float(linha["dose_mg"])
            if medicamento in anteriores:
                anterior = anteriores[medicamento]
                if dose > anterior * 2:
                    tipo, score = "salto_dose", 0.85
                    evidencias.append(f"Dose de {medicamento} aumentou de {anterior:g} para {dose:g} mg")
            if linha["acao"] == "inicio" and medicamento in ("heparina", "warfarina", "insulina"):
                tipo = tipo or "inicio_alta_vigilancia"
                score = max(score, 0.8)
                evidencias.append(f"Início de medicamento de alta vigilância: {medicamento}")
            nomes = set(grupo["medicamento"].str.lower())
            for pares, explicacao in interacoes.items():
                if pares <= nomes:
                    tipo = tipo or "interacao_prescricao"
                    score = max(score, 0.82)
                    evidencias.append(explicacao)
            if linha["acao"] == "suspensao" and dose >= 20:
                tipo = tipo or "suspensao_sem_desmame"
                score = max(score, 0.78)
                evidencias.append(f"Suspensão abrupta registrada para {medicamento} sem desmame")
            if evidencias:
                achados.append(AchadoPrescrição("prescricao", score, 0.95, "ALERTA" if score < 0.9 else "CRITICO", evidencias, linha["timestamp"].isoformat(), paciente, tipo or "prescricao_anomala"))
            anteriores[medicamento] = dose
    return achados

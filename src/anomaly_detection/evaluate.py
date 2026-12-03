"""Avaliação contra gabarito sintético."""
from __future__ import annotations
from datetime import timedelta
import pandas as pd


def avaliar(gabarito: pd.DataFrame, alertas: list[dict]) -> dict:
    verdadeiros = 0
    latencias = []
    correspondidos = set()
    for alerta in alertas:
        instante = pd.Timestamp(alerta["timestamp"])
        for indice, linha in gabarito.iterrows():
            if (alerta["paciente"] == linha["paciente"] and indice not in correspondidos and
                pd.Timestamp(linha["inicio"]).tz_convert("UTC") <= instante <= pd.Timestamp(linha["fim"]).tz_convert("UTC")):
                verdadeiros += 1
                correspondidos.add(indice)
                latencias.append(max(0.0, (instante - pd.Timestamp(linha["inicio"]).tz_convert("UTC")).total_seconds() / 60))
    detecoes = len(correspondidos)
    tp = verdadeiros
    fp = len(alertas) - tp
    fn = len(gabarito) - detecoes
    precisao = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precisao * recall / (precisao + recall) if precisao + recall else 0.0
    return {"precisao": round(precisao, 4), "recall": round(recall, 4), "f1": round(f1, 4), "latencia_media_min": round(sum(latencias) / len(latencias), 2) if latencias else 0.0, "latencia_maxima_min": round(max(latencias), 2) if latencias else 0.0}

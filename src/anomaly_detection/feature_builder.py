"""Construção de features temporais e robustas por paciente."""
from __future__ import annotations
import numpy as np
import pandas as pd


def z_robusto(valores: pd.Series) -> pd.Series:
    mediana = float(valores.median())
    mad = float(np.median(np.abs(valores.to_numpy() - mediana)))
    # Baseline individual; z robusto usa mediana/MAD para não deixar anomalia contaminar a média.
    escala = 1.4826 * mad if mad > 1e-6 else float(valores.std(ddof=0) or 1.0)
    return (valores - mediana) / escala


def construir_features(dados: pd.DataFrame) -> pd.DataFrame:
    dados = dados.copy().sort_values(["paciente", "timestamp"])
    colunas = ["fc", "pa_sistolica", "pa_diastolica", "spo2", "fr", "temperatura"]
    for coluna in colunas:
        dados[f"z_{coluna}"] = dados.groupby("paciente", group_keys=False)[coluna].transform(z_robusto)
    dados["ear_score"] = dados[[f"z_{c}" for c in colunas]].abs().clip(upper=8).mean(axis=1) / 8
    dados["ear_score"] = dados["ear_score"].clip(0, 1)
    return dados

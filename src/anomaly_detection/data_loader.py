"""Carregamento validado dos dados sintéticos."""
from __future__ import annotations
from pathlib import Path
import pandas as pd


def carregar_csv(caminho: Path, obrigatorio: bool = True) -> pd.DataFrame:
    if not caminho.exists():
        if obrigatorio:
            raise FileNotFoundError("CSV ausente; execute python -m src.data_generation.sample_data")
        return pd.DataFrame()
    dados = pd.read_csv(caminho)
    if "timestamp" in dados:
        dados["timestamp"] = pd.to_datetime(dados["timestamp"], utc=True)
    return dados

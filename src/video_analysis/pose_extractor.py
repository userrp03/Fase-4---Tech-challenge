"""Extração de pose com backend keypoints, MediaPipe ou API dicionária."""
from __future__ import annotations
from dataclasses import dataclass
import pandas as pd
from src.common.config import CAMINHO_KEYPOINTS


@dataclass
class Pose:
    timestamp: str
    juntas: dict[str, float]
    qualidade: float


def carregar_keypoints(caminho=CAMINHO_KEYPOINTS) -> list[Pose]:
    if not caminho.exists():
        raise FileNotFoundError("Keypoints ausentes; execute python -m src.data_generation.sample_data")
    dados = pd.read_csv(caminho)
    poses = []
    for _, linha in dados.iterrows():
        poses.append(Pose(str(linha["timestamp"]), {"amplitude": float(linha["amplitude"]), "assimetria": float(linha["assimetria"]), "angulo_tronco": float(linha["angulo_tronco"])}, float(linha["qualidade"])))
    return poses

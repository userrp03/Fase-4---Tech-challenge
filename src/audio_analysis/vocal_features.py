"""Features acústicas locais sem dependência de chave."""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np


@dataclass
class FeaturesVocais:
    f0_hz: float
    jitter: float
    shimmer: float
    hnr_db: float
    taxa_articulacao: float
    proporcao_pausa: float


def extrair(wav: np.ndarray, taxa: int, transcricao: str = "") -> FeaturesVocais:
    if wav.size == 0:
        raise ValueError("Áudio curto ou sem fala detectada; duração mínima não alcançada")
    wav = wav.astype(float)
    if wav.ndim > 1:
        wav = wav.mean(axis=1)
    rms = float(np.sqrt(np.mean(wav**2)))
    potencia_ruido = float(np.mean((wav - np.mean(wav))**2))
    energia = np.abs(wav)
    limiar = max(rms * 0.1, 1e-6)
    pausado = float(np.mean(energia < limiar))
    zeros = np.where(np.diff(np.sign(wav)))[0]
    duracao = len(wav) / taxa
    f0 = float(len(zeros) / max(duracao, 1e-6) / 2)
    ciclos = np.maximum(np.diff(np.abs(wav[np.abs(wav) > limiar])), 0)
    jitter = float(np.std(ciclos) / max(np.mean(ciclos), 1e-6)) if ciclos.size else 0.0
    shimmer = float(np.std(np.abs(wav)) / max(rms, 1e-6))
    hnr = float(10 * np.log10(max(rms**2, 1e-12)/max(potencia_ruido, 1e-12)))
    palavras = len(transcricao.split())
    taxa_articulacao = palavras / max(duracao, 1e-6)
    return FeaturesVocais(f0, jitter, shimmer, hnr, taxa_articulacao, pausado)

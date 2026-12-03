"""Detecção de queda de amplitude e assimetria com baseline individual."""
from __future__ import annotations
from dataclasses import dataclass
from .config import BASELINE_FRAÇÃO, EPISÓDIO_CONSECUTIVO, AMPLITUDE_PISO, ASSIMETRIA_PISO
from .pose_extractor import Pose


@dataclass
class EventoVídeo:
    modalidade: str
    score: float
    confianca: float
    nivel: str
    evidencias: list[str]
    timestamp: str
    paciente: str
    tipo: str


def detectar(poses: list[Pose], paciente: str = "paciente_01") -> list[EventoVídeo]:
    if not poses:
        return []
    corte = max(1, int(len(poses) * BASELINE_FRAÇÃO))
    amp_base = sum(p.juntas["amplitude"] for p in poses[:corte])/corte
    assim_base = sum(p.juntas["assimetria"] for p in poses[:corte])/corte
    consecutivos_amp = consecutivos_assim = 0
    eventos = []
    for pose in poses:
        amp = pose.juntas["amplitude"]
        assim = pose.juntas["assimetria"]
        consecutivos_amp = consecutivos_amp + 1 if amp < amp_base * 0.8 or amp < AMPLITUDE_PISO else 0
        consecutivos_assim = consecutivos_assim + 1 if assim > assim_base + ASSIMETRIA_PISO else 0
        if consecutivos_amp >= EPISÓDIO_CONSECUTIVO:
            score = min(1.0, (amp_base-amp)/amp_base)
            eventos.append(EventoVídeo("video", score, pose.qualidade, "ALERTA" if score>=0.75 else "ATENCAO", [f"Amplitude caiu de baseline {amp_base:.1f} para {amp:.1f}"], pose.timestamp, paciente, "queda_amplitude"))
        if consecutivos_assim >= EPISÓDIO_CONSECUTIVO:
            score = min(1.0, (assim-assim_base)/40)
            eventos.append(EventoVídeo("video", score, pose.qualidade, "ALERTA", [f"Assimetria subiu de baseline {assim_base:.1f} para {assim:.1f}"], pose.timestamp, paciente, "aumento_assimetria"))
    # Evita duplicação por janela: mantém o primeiro de cada tipo.
    únicos = {}
    for evento in eventos:
        únicos.setdefault(evento.tipo, evento)
    return list(únicos.values())

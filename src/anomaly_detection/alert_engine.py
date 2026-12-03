"""Debounce, escalada e persistência de alertas."""
from __future__ import annotations
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
import os
import requests

NIVEIS = {"INFO": 0, "ATENCAO": 1, "ALERTA": 2, "CRITICO": 3}
COOLDOWN_MINUTOS = 15


@dataclass
class Alerta:
    timestamp: str
    paciente: str
    tipo: str
    modalidade: str
    nivel: str
    score: float
    confianca: float
    evidencias: list[str]


class AlertEngine:
    def __init__(self, cooldown_minutos: int = COOLDOWN_MINUTOS) -> None:
        self.cooldown = timedelta(minutes=cooldown_minutos)
        self.ultimo: dict[tuple[str, str], tuple[datetime, str]] = {}

    def processar(self, achado: object) -> Alerta | None:
        timestamp = datetime.fromisoformat(achado.timestamp).astimezone(timezone.utc)
        chave = (achado.paciente, achado.tipo)
        anterior = self.ultimo.get(chave)
        if anterior:
            instante, nivel = anterior
            if timestamp - instante < self.cooldown:
                # Escalada é liberada imediatamente; repetição no mesmo nível é suprimida.
                if NIVEIS[achado.nivel] <= NIVEIS[nivel]:
                    return None
        self.ultimo[chave] = (timestamp, achado.nivel)
        return Alerta(achado.timestamp, achado.paciente, achado.tipo, achado.modalidade, achado.nivel, achado.score, achado.confianca, achado.evidencias)


def persistir_alertas(caminho: Path, alertas: list[Alerta]) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_suffix(caminho.suffix + ".tmp")
    with temporario.open("w", encoding="utf-8") as arquivo:
        for alerta in alertas:
            arquivo.write(__import__("json").dumps(asdict(alerta), ensure_ascii=False) + "\n")
    os.replace(temporario, caminho)


def enviar_webhook(alertas: list[Alerta]) -> None:
    url = os.getenv("WEBHOOK_URL", "")
    if not url:
        return
    try:
        requests.post(url, json=[asdict(a) for a in alertas], timeout=5)
    except requests.RequestException:
        return

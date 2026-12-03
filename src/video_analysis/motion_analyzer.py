"""Cinemática simplificada: ângulos, simetria, velocidade e jerk."""
from __future__ import annotations
from dataclasses import dataclass
from math import acos, degrees
from typing import Iterable


@dataclass
class Cinética:
    angulo_articular: float
    simetria: float
    velocidade: float
    jerk: float


def angulo_articular(a: tuple[float,float], b: tuple[float,float], c: tuple[float,float]) -> float:
    ab = (a[0]-b[0], a[1]-b[1]); cb = (c[0]-b[0], c[1]-b[1])
    den = max(1e-9, (ab[0]*ab[0]+ab[1]*ab[1])**0.5*(cb[0]*cb[0]+cb[1]*cb[1])**0.5)
    return degrees(acos(max(-1.0, min(1.0, (ab[0]*cb[0]+ab[1]*cb[1])/den))))


def contar_repeticoes(valores: Iterable[float], limiar: float = 0.0) -> int:
    valores = list(valores)
    cruzamentos = sum(v1 <= limiar < v2 or v2 <= limiar < v1 for v1,v2 in zip(valores, valores[1:]))
    return cruzamentos // 2


def analisar_amplitude(posicoes: list[float]) -> tuple[float,float]:
    if len(posicoes) < 2:
        return (0.0, 0.0)
    velocidade = abs(posicoes[-1]-posicoes[-2])
    jerk = abs(posicoes[-1]-2*posicoes[-2]+posicoes[-3]) if len(posicoes)>=3 else 0.0
    return velocidade, jerk

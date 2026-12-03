"""Fusão tardia ponderada por modalidade e confiança."""
from __future__ import annotations
from dataclasses import dataclass

PESOS_PADRAO = {"video": 0.25, "audio": 0.25, "vitais": 0.25, "texto": 0.10, "prescricao": 0.10, "mobilidade": 0.05}
NIVEIS = ("INFO", "ATENCAO", "ALERTA", "CRITICO")


@dataclass
class Contribuicao:
    modalidade: str
    score: float
    confianca: float
    peso_base: float
    peso_efetivo: float
    evidencias: list[str]


@dataclass
class RiscoFuso:
    paciente: str
    risco: float
    nivel: str
    contribuicoes: list[Contribuicao]
    ausentes: list[str]
    divergencia: str


def nivel(risco: float) -> str:
    if risco >= 0.85: return "CRITICO"
    if risco >= 0.65: return "ALERTA"
    if risco >= 0.40: return "ATENCAO"
    return "INFO"


def fundir(paciente: str, achados: dict[str, object]) -> RiscoFuso:
    presentes = [nome for nome in PESOS_PADRAO if nome in achados]
    ausentes = [nome for nome in PESOS_PADRAO if nome not in achados]
    denominador = sum(PESOS_PADRAO[n] * float(getattr(achados[n], "confianca", 0.0)) for n in presentes)
    contribuicoes = []
    risco = 0.0
    for nome in presentes:
        achado = achados[nome]
        confianca = float(getattr(achado, "confianca", 0.0))
        peso = PESOS_PADRAO[nome] * confianca
        peso_efetivo = peso / denominador if denominador else 0.0
        score = float(getattr(achado, "score", 0.0))
        risco += peso_efetivo * score
        evidencias = list(getattr(achado, "evidencias", []))
        contribuicoes.append(Contribuicao(nome, score, confianca, PESOS_PADRAO[nome], peso_efetivo, evidencias))
    contribuicoes.sort(key=lambda item: item.peso_efetivo, reverse=True)
    niveis = [NIVEIS.index(str(getattr(achados[n], "nivel", "INFO"))) for n in presentes]
    divergencia = "Confirmação de sensor precede escalada: modalidades discordam em nível." if len(set(niveis)) > 1 else "Modalidades coerentes ou fonte única."
    return RiscoFuso(paciente, min(1.0, risco), nivel(risco), contribuicoes, ausentes, divergencia)

"""Detecção de termos críticos com tratamento de negação."""
from __future__ import annotations
from dataclasses import dataclass

VOCABULÁRIO = {"respiratorio": ("falta de ar", "dispneia"), "cardiovascular": ("dor no peito", "angina"), "fadiga": ("cansado", "exausto")}
NEGACOES = ("nega", "sem", "não", "nunca")


@dataclass
class TermoCrítico:
    categoria: str
    termo: str
    afirmado: bool


def detectar(texto: str) -> list[TermoCrítico]:
    texto_lower = texto.lower()
    achados = []
    tokens = texto_lower.replace(".", " ").replace(",", " ").split()
    for categoria, termos in VOCABULÁRIO.items():
        for termo in termos:
            inicio = texto_lower.find(termo)
            if inicio < 0:
                continue
            palavras_antes = texto_lower[:inicio].split()
            negado = any(n in palavras_antes[-4:] for n in NEGACOES)
            achados.append(TermoCrítico(categoria, termo, not negado))
    return achados

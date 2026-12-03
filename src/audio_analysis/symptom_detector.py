"""Hipóteses de fadiga vocal, disartria e desconforto respiratório."""
from __future__ import annotations
from dataclasses import dataclass
from .vocal_features import FeaturesVocais
from .critical_terms import TermoCrítico


@dataclass
class Hipótese:
    nome: str
    score: float
    evidencias: list[str]


def detectar(features: FeaturesVocais, termos: list[TermoCrítico]) -> list[Hipótese]:
    respiratorio = sum(t.afirmado for t in termos if t.categoria == "respiratorio")
    fadiga_lexica = sum(t.afirmado for t in termos if t.categoria == "fadiga")
    fadiga = min(1.0, features.jitter * 0.15 + features.proporcao_pausa * 0.5 + 0.7 * fadiga_lexica)
    disartria = min(1.0, features.jitter * 0.3 + features.shimmer * 0.5 + 0.35 * fadiga_lexica)
    desconforto = min(1.0, 0.45 * respiratorio + features.proporcao_pausa * 0.25)
    return [Hipótese("fadiga_vocal", round(fadiga, 3), [f"jitter={features.jitter:.3f}"]), Hipótese("disartria", round(disartria, 3), [f"shimmer={features.shimmer:.3f}"]), Hipótese("desconforto_respiratorio", round(desconforto, 3), [f"termos respiratórios afirmados={respiratorio}"])]

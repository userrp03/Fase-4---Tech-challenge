"""Gerador determinístico dos dados sintéticos multimodais."""
from __future__ import annotations

import csv
from pathlib import Path
import numpy as np
import soundfile as sf

from src.common.config import RAIZ_PROJETO
from src.common.io_utils import ensure_dirs, save_csv

SEED = 4010
JANELA_MINUTOS = 5
TEMPO_MINUTOS = 8 * 60


def _timestamp(minuto: int) -> str:
    return f"2026-01-01T{minuto // 60:02d}:{minuto % 60:02d}:00+00:00"


def gerar_vitais() -> None:
    rng = np.random.default_rng(SEED)
    linhas = []
    for paciente in ("paciente_01", "paciente_02", "paciente_03"):
        base = {"paciente_01": (78, 118, 76, 96, 16, 36.8), "paciente_02": (72, 112, 70, 97, 15, 36.6), "paciente_03": (85, 125, 82, 95, 18, 37.0)}[paciente]
        for minuto in range(0, TEMPO_MINUTOS + 1, JANELA_MINUTOS):
            ruido = rng.normal(0, 0.35, 6)
            fc, pas, pad, spo2, fr, temp = base
            if paciente == "paciente_01" and 120 <= minuto <= 180:
                fc, pas, spo2, fr = fc + 32, pas + 28, spo2 - 7, fr + 8
            if paciente == "paciente_02" and 250 <= minuto <= 300:
                temp = temp + 1.8
            linhas.append({"timestamp": _timestamp(minuto), "paciente": paciente, "fc": round(fc + ruido[0], 2), "pa_sistolica": round(pas + ruido[1], 2), "pa_diastolica": round(pad + ruido[2], 2), "spo2": round(spo2 + ruido[3], 2), "fr": round(fr + ruido[4], 2), "temperatura": round(temp + ruido[5], 2)})
    save_csv(RAIZ_PROJETO / "data" / "vitals" / "raw" / "sinais_vitais.csv", linhas)


def gerar_demais_dados() -> None:
    prescricoes = []
    for minuto in range(0, TEMPO_MINUTOS + 1, 60):
        prescricoes.append({"timestamp": _timestamp(minuto), "paciente": "paciente_01", "medicamento": "metoprolol", "dose_mg": 25 if minuto < 120 else (25 if minuto == 120 else 75), "acao": "dose"})
    prescricoes += [{"timestamp": _timestamp(180), "paciente": "paciente_01", "medicamento": "heparina", "dose_mg": 5000, "acao": "inicio"}, {"timestamp": _timestamp(210), "paciente": "paciente_01", "medicamento": "ibuprofeno", "dose_mg": 400, "acao": "inicio"}, {"timestamp": _timestamp(300), "paciente": "paciente_02", "medicamento": "prednisona", "dose_mg": 40, "acao": "suspensao"}]
    save_csv(RAIZ_PROJETO / "data" / "prescriptions" / "raw" / "prescricoes.csv", prescricoes)

    mobilidade = []
    for paciente in ("paciente_01", "paciente_02", "paciente_03"):
        for hora in range(8):
            passos = 900
            fora_leito = 55
            velocidade = 0.9
            if paciente == "paciente_02" and hora >= 4:
                passos, fora_leito, velocidade = 180, 12, 0.35
            mobilidade.append({"timestamp": f"2026-01-01T{hora:02d}:00:00+00:00", "paciente": paciente, "passos": passos, "tempo_fora_leito_min": fora_leito, "velocidade_marcha": velocidade})
    save_csv(RAIZ_PROJETO / "data" / "mobility" / "raw" / "mobilidade.csv", mobilidade)

    evolucoes = [{"timestamp": "2026-01-01T02:00:00+00:00", "paciente": "paciente_01", "texto": "Paciente apresenta piora da dispneia, sem melhora após fisioterapia."}, {"timestamp": "2026-01-01T02:00:00+00:00", "paciente": "paciente_03", "texto": "Paciente está estável e relata melhora progressiva da dor."}, {"timestamp": "2026-01-01T02:00:00+00:00", "paciente": "paciente_02", "texto": "Nega dor no peito e nega falta de ar."}]
    save_csv(RAIZ_PROJETO / "data" / "clinical_notes" / "raw" / "evolucoes.csv", evolucoes)


def gerar_keypoints() -> None:
    linhas = []
    for segundo in range(60):
        amplitude = 75 if segundo < 20 else 48
        assimetria = 5 if segundo < 20 else 24
        ruido = (segundo % 5) * 0.2
        linhas.append({"timestamp": f"2026-01-01T00:00:{segundo:02d}+00:00", "paciente": "paciente_01", "amplitude": amplitude + ruido, "assimetria": assimetria + ruido, "angulo_tronco": 8 + (segundo - 20) * 0.1 if segundo >= 20 else 8, "qualidade": 0.95})
    save_csv(RAIZ_PROJETO / "data" / "video" / "keypoints" / "keypoints.csv", linhas)


def gerar_audio() -> None:
    diretorio = RAIZ_PROJETO / "data" / "audio" / "raw"
    transcricao = RAIZ_PROJETO / "data" / "audio" / "transcripts"
    diretorio.mkdir(parents=True, exist_ok=True)
    transcricao.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    taxa = 16000
    for nome, frequencia, fadiga in (("paciente_01_fadiga", 145, True), ("paciente_03_estavel", 185, False)):
        duracao = 3.0
        tempo = np.arange(int(taxa * duracao)) / taxa
        jitter = 0.018 if fadiga else 0.003
        voz = 0.22 * np.sin(2 * np.pi * frequencia * tempo) * (1 + jitter * np.sin(2 * np.pi * 11 * tempo))
        voz += 0.03 * rng.normal(size=voz.shape)
        sf.write(diretorio / f"{nome}.wav", voz, taxa)
        texto = "Estou com falta de ar e muito cansado, dor no peito continua." if fadiga else "Estou estável e sem dor no peito."
        (transcricao / f"{nome}.txt").write_text(texto, encoding="utf-8")


def gerar_gabarito() -> None:
    linhas = [{"paciente": "paciente_01", "tipo": "deterioracao_vital", "inicio": "2026-01-01T02:00:00+00:00", "fim": "2026-01-01T03:00:00+00:00", "valor": 1}, {"paciente": "paciente_02", "tipo": "deterioracao_mobilidade", "inicio": "2026-01-01T04:00:00+00:00", "fim": "2026-01-01T07:00:00+00:00", "valor": 1}, {"paciente": "paciente_01", "tipo": "queda_amplitude", "inicio": "2026-01-01T00:00:20+00:00", "fim": "2026-01-01T00:01:00+00:00", "valor": 1}]
    save_csv(RAIZ_PROJETO / "data" / "gabarito.csv", linhas)


def gerar_tudo() -> None:
    ensure_dirs()
    gerar_vitais()
    gerar_demais_dados()
    gerar_keypoints()
    gerar_audio()
    gerar_gabarito()


if __name__ == "__main__":
    gerar_tudo()
    print("dados sintéticos gerados")

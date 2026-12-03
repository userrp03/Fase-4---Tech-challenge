"""Pipeline isolado de análise acústica."""
from __future__ import annotations
import argparse
from dataclasses import asdict
from pathlib import Path
import soundfile as sf

from src.common.config import RAIZ_PROJETO
from src.audio_analysis.vocal_features import extrair
from src.audio_analysis.critical_terms import detectar
from src.audio_analysis.symptom_detector import detectar as detectar_sintomas
from src.audio_analysis.azure_client import analisar_audio
from src.audio_analysis.report_builder import gerar


def executar() -> list[dict]:
    diretorio_raw = RAIZ_PROJETO / "data" / "audio" / "raw"
    diretorio_txt = RAIZ_PROJETO / "data" / "audio" / "transcripts"
    resultados = []
    if not diretorio_raw.exists():
        raise FileNotFoundError("Áudios ausentes; execute python -m src.data_generation.sample_data")
    for wav in sorted(diretorio_raw.glob("*.wav")):
        transcricao = (diretorio_txt / f"{wav.stem}.txt")
        texto = transcricao.read_text(encoding="utf-8") if transcricao.exists() else ""
        audio, taxa = sf.read(wav)
        if len(audio) / taxa < 1.0:
            raise ValueError("Áudio curto ou sem fala detectada; mínimo necessário é 1 segundo")
        features = extrair(audio, taxa, texto)
        azure = analisar_audio(wav, texto)
        termos = detectar(azure["transcricao"])
        hipoteses = detectar_sintomas(features, termos)
        resultado = {"provider": azure["provider"], "transcricao": azure["transcricao"], "sentimento": azure["sentimento"], "features": asdict(features), "termos": [asdict(t) for t in termos], "hipoteses": [asdict(h) for h in hipoteses]}
        resultados.append(resultado)
        gerar(wav.stem, resultado, RAIZ_PROJETO / "reports" / "audio_analysis")
    return resultados


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.parse_args()
    resultados = executar()
    print("arquivos de áudio", len(resultados))


if __name__ == "__main__":
    main()

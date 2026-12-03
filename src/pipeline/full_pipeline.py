"""Orquestrador completo das seis modalidades."""
from __future__ import annotations
import argparse
import time
from dataclasses import asdict

from src.common.io_utils import ensure_dirs
from src.common.config import RAIZ_PROJETO
from .video_pipeline import executar as executar_video
from .audio_pipeline import executar as executar_audio
from .anomaly_pipeline import executar as executar_anomalias
from src.anomaly_detection.data_loader import carregar_csv
from src.anomaly_detection.config import COOLDOWN_MINUTOS
from src.fusion.fusion_engine import fundir
from src.fusion.patient_report import gerar_relatorio


def executar() -> dict:
    ensure_dirs()
    inicio = time.perf_counter()
    eventos_video = executar_video()
    resultados_audio = executar_audio()
    resumo_anomalias = executar_anomalias()
    pacientes = ("paciente_01", "paciente_02", "paciente_03")
    relatório = {}
    for paciente in pacientes:
        achados = {}
        evento = next((e for e in eventos_video if e.paciente == paciente), None)
        if evento:
            achados["video"] = evento
        audio = next((a for a in resultados_audio if paciente in a["transcricao"] or paciente in a.get("provider", "") or a is resultados_audio[0] and paciente == "paciente_01" or a is resultados_audio[1] and paciente == "paciente_03"), None)
        if audio:
            hipoteses = audio["hipoteses"]
            maior = max(hipoteses, key=lambda h: h["score"])
            class AchadoAudio:
                score = maior["score"]
                confianca = 0.85
                nivel = "ALERTA" if score >= 0.65 else "ATENCAO"
                evidencias = maior["evidencias"]
            achados["audio"] = AchadoAudio()
        import json
        caminho_alertas = RAIZ_PROJETO / "reports" / "anomaly_detection" / "alerts.jsonl"
        achados_modos = []
        if caminho_alertas.exists():
            achados_modos = [json.loads(linha) for linha in caminho_alertas.read_text(encoding="utf-8").splitlines()]
        melhor_por_modalidade = {}
        for achado in achados_modos:
            if achado["paciente"] == paciente:
                atual = melhor_por_modalidade.get(achado["modalidade"])
                if atual is None or achado["score"] > atual["score"]:
                    melhor_por_modalidade[achado["modalidade"]] = achado
        achados.update(melhor_por_modalidade)
        risco = fundir(paciente, achados)
        gerar_relatorio(paciente, risco, RAIZ_PROJETO / "reports" / "fusion")
        relatório[paciente] = asdict(risco)
    resumo = {"pacientes": relatório, "tempo_execucao_segundos": round(time.perf_counter() - inicio, 4), "alertas_anomalias": resumo_anomalias["contagem"]}
    from src.common.io_utils import save_json
    save_json(RAIZ_PROJETO / "reports" / "fused_summary.json", resumo)
    return resumo


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.parse_args()
    resumo = executar()
    print("Resumo multimodal:")
    for paciente, risco in resumo["pacientes"].items():
        print(paciente, risco["risco"], risco["nivel"])


if __name__ == "__main__":
    main()

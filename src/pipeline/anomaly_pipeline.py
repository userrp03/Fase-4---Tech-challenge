"""Pipeline isolado de sinais, prescrição, mobilidade e texto clínico."""
from __future__ import annotations
from dataclasses import asdict
import argparse
import time

from src.common.config import CAMINHO_VITAIS, CAMINHO_PRESCRICOES, CAMINHO_MOVIMENTACAO, CAMINHO_NOTAS, CAMINHO_GABARITO, RAIZ_PROJETO
from src.common.io_utils import save_json, save_markdown
from src.anomaly_detection.data_loader import carregar_csv
from src.anomaly_detection.feature_builder import construir_features
from src.anomaly_detection.detectors import detectar_zrobusto, detectar_isolation_forest, detectar_regras_seguras
from src.anomaly_detection.prescription_analyzer import analisar as analisar_prescricao
from src.anomaly_detection.mobility_analyzer import analisar as analisar_mobilidade
from src.anomaly_detection.clinical_evolution import analisar as analisar_texto
from src.anomaly_detection.alert_engine import AlertEngine, persistir_alertas, enviar_webhook
from src.anomaly_detection.evaluate import avaliar


def executar() -> dict:
    inicio = time.perf_counter()
    vitais = construir_features(carregar_csv(CAMINHO_VITAIS))
    achados = detectar_zrobusto(vitais) + detectar_isolation_forest(vitais) + detectar_regras_seguras(vitais)
    achados += analisar_prescricao(carregar_csv(CAMINHO_PRESCRICOES))
    achados += analisar_mobilidade(carregar_csv(CAMINHO_MOVIMENTACAO))
    achados += analisar_texto(carregar_csv(CAMINHO_NOTAS))
    motor = AlertEngine()
    alertas = [a for achado in achados if (a := motor.processar(achado)) is not None]
    diretorio = RAIZ_PROJETO / "reports" / "anomaly_detection"
    persistir_alertas(diretorio / "alerts.jsonl", alertas)
    enviar_webhook(alertas)
    gabarito = carregar_csv(CAMINHO_GABARITO)
    metricas = avaliar(gabarito, [asdict(a) for a in alertas])
    resumo = {"contagem": len(alertas), "por_nivel": {nivel: sum(a.nivel == nivel for a in alertas) for nivel in ("INFO", "ATENCAO", "ALERTA", "CRITICO")}, "por_tipo": {tipo: sum(a.tipo == tipo for a in alertas) for tipo in sorted(set(a.tipo for a in alertas))}, "metricas": metricas, "tempo_execucao_segundos": round(time.perf_counter() - inicio, 4)}
    save_json(diretorio / "alerts_summary.json", resumo)
    save_json(diretorio / "evolucao_clinica.json", [asdict(a) for a in achados if a.modalidade == "texto"])
    save_markdown(diretorio / "relatorio.md", "# Anomalias clínicas\n\n" + "\n".join(f"- **{a.paciente}** {a.timestamp}: {a.tipo} ({a.nivel}) — {'; '.join(a.evidencias)}" for a in alertas))
    return resumo


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.parse_args()
    resumo = executar()
    print("alertas", resumo["contagem"])
    print("latência média (min)", resumo["metricas"]["latencia_media_min"])


if __name__ == "__main__":
    main()

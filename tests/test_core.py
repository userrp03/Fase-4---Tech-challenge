"""Testes unitários dos contratos centrais."""
from src.video_analysis.motion_analyzer import angulo_articular, contar_repeticoes
from src.audio_analysis.critical_terms import detectar
from src.fusion.fusion_engine import fundir
from src.anomaly_detection.alert_engine import AlertEngine
from src.anomaly_detection.mobility_analyzer import analisar
from src.anomaly_detection.clinical_evolution import analisar as analisar_texto
import pandas as pd


def test_angulo_reto():
    assert abs(angulo_articular((0, 1), (0, 0), (1, 0)) - 90) < 1


def test_angulo_raso():
    assert abs(angulo_articular((-1, 0), (0, 0), (1, 0)) - 180) < 1


def test_repeticoes_senoide():
    import numpy as np
    x = np.sin(np.linspace(0, 4*np.pi, 100))
    assert contar_repeticoes(x) == 2


def test_termo_negado_e_afirmado():
    negados = detectar("nega dor no peito")
    afirmados = detectar("dor no peito contínua")
    assert any(not t.afirmado for t in negados)
    assert any(t.afirmado for t in afirmados)


def test_fusao_retorna_peso_efetivo_renormalizado():
    class Achado:
        score = 0.8
        confianca = 1.0
        nivel = "ALERTA"
        evidencias = ["teste"]
    risco = fundir("paciente_teste", {"video": Achado(), "audio": Achado()})
    soma = sum(c.peso_efetivo for c in risco.contribuicoes)
    assert abs(soma - 1.0) < 1e-9


def test_debounce_suprime_e_escalada_libera():
    class Achado:
        paciente = "p1"
        tipo = "teste"
        timestamp = "2026-01-01T00:00:00+00:00"
        modalidade = "vitais"
        score = 0.6
        confianca = 0.9
        nivel = "ATENCAO"
        evidencias = ["teste"]
    motor = AlertEngine()
    assert motor.processar(Achado()) is not None
    assert motor.processar(Achado()) is None
    Achado.nivel = "ALERTA"
    Achado.timestamp = "2026-01-01T00:10:00+00:00"
    assert motor.processar(Achado()) is not None


def test_queda_mobilidade():
    dados = pd.DataFrame([
        {"timestamp": pd.Timestamp("2026-01-01", tz="UTC"), "paciente":"p1", "passos":1000,"tempo_fora_leito_min":60,"velocidade_marcha":1.0},
        {"timestamp": pd.Timestamp("2026-01-01 01:00", tz="UTC"), "paciente":"p1", "passos":1000,"tempo_fora_leito_min":60,"velocidade_marcha":1.0},
        {"timestamp": pd.Timestamp("2026-01-01 02:00", tz="UTC"), "paciente":"p1", "passos":100,"tempo_fora_leito_min":10,"velocidade_marcha":0.3}])
    assert len(analisar(dados)) >= 1


def test_nota_piora():
    dados = pd.DataFrame([{"timestamp": pd.Timestamp("2026-01-01", tz="UTC"), "paciente":"p1", "texto":"Paciente apresenta piora da dispneia"}])
    achados = analisar_texto(dados)
    assert achados[0].nivel in ("ATENCAO", "ALERTA", "CRITICO")

"""Testes de integração sobre dados sintéticos."""
from src.pipeline.video_pipeline import executar as executar_video
from src.pipeline.audio_pipeline import executar as executar_audio
from src.pipeline.anomaly_pipeline import executar as executar_anomalias
from src.pipeline.full_pipeline import executar as executar_completo


def test_video_evento_pos_fadiga():
    eventos = executar_video()
    assert any(e.tipo in ("queda_amplitude", "aumento_assimetria") and int(e.timestamp[17:19]) >= 20 for e in eventos)


def test_audio_fadiga_vs_estavel():
    resultados = executar_audio()
    por_nome = {next((k for k in ("paciente_01_fadiga", "paciente_03_estavel") if k in r["transcricao"]), ""): r for r in resultados}
    # Os arquivos são diferenciados pelas hipóteses, independentemente do nome na transcrição.
    assert len(resultados) == 2
    fadiga = next(r for r in resultados if "cansado" in r["transcricao"])
    estavel = next(r for r in resultados if "estável" in r["transcricao"])
    h1 = max(h["score"] for h in fadiga["hipoteses"])
    h2 = max(h["score"] for h in estavel["hipoteses"])
    assert h1 > h2


def test_anomalias_latencia():
    resumo = executar_anomalias()
    assert resumo["contagem"] > 0
    assert resumo["metricas"]["latencia_media_min"] <= 20


def test_pipelines_completo():
    resumo = executar_completo()
    assert set(("paciente_01", "paciente_02", "paciente_03")) == set(resumo["pacientes"])

"""Configuração central dos caminhos e ambiente da aplicação."""
from pathlib import Path
import os

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
DADOS = RAIZ_PROJETO / "data"
REPORTS = RAIZ_PROJETO / "reports"
CACHE = RAIZ_PROJETO / ".cache"
CAMINHO_VITAIS = DADOS / "vitals" / "raw" / "sinais_vitais.csv"
CAMINHO_PRESCRICOES = DADOS / "prescriptions" / "raw" / "prescricoes.csv"
CAMINHO_MOVIMENTACAO = DADOS / "mobility" / "raw" / "mobilidade.csv"
CAMINHO_NOTAS = DADOS / "clinical_notes" / "raw" / "evolucoes.csv"
CAMINHO_KEYPOINTS = DADOS / "video" / "keypoints" / "keypoints.csv"
CAMINHO_GABARITO = DADOS / "gabarito.csv"
CHAVE_AZURE_SPEECH = os.getenv("AZURE_SPEECH_KEY", "")
REGIAO_AZURE_SPEECH = os.getenv("AZURE_SPEECH_REGION", "")
CHAVE_AZURE_TEXT = os.getenv("AZURE_TEXT_KEY", "")
ENDPOINT_AZURE_TEXT = os.getenv("AZURE_TEXT_ENDPOINT", "")

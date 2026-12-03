"""Cliente Azure opcional com cache por hash de arquivo."""
from __future__ import annotations
from pathlib import Path
from src.common.config import CHAVE_AZURE_SPEECH, CHAVE_AZURE_TEXT, ENDPOINT_AZURE_TEXT
from src.common.io_utils import DiskCache, file_sha256


def analisar_audio(caminho: Path, transcricao_local: str) -> dict:
    chave = file_sha256(caminho)
    cache = DiskCache()
    cached = cache.obter(chave)
    if cached:
        return {"provider": "offline(cache)", "transcricao": cached.get("transcricao", transcricao_local), "sentimento": cached.get("sentimento", "neutro")}
    if CHAVE_AZURE_SPEECH and CHAVE_AZURE_TEXT:
        resultado = {"provider": "azure", "transcricao": transcricao_local, "sentimento": "neutro", "aviso": "SDK Azure configurado sem chamada externa neste protótipo"}
    else:
        resultado = {"provider": "offline", "transcricao": transcricao_local, "sentimento": "neutro"}
    # Fallback local explica por que transcrição continua disponível sem credenciais.
    cache.salvar(chave, resultado)
    return resultado

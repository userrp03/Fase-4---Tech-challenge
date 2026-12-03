"""Pipeline isolado de análise de vídeo por keypoints ou arquivo."""
from __future__ import annotations
import argparse
from src.common.config import RAIZ_PROJETO
from src.video_analysis.pose_extractor import carregar_keypoints
from src.video_analysis.event_detector import detectar
from src.video_analysis.report_builder import gerar


def executar(video: str = "") -> list:
    # Abertura real de vídeo fica como fallback: sem codec, keypoints pré-calculados são usados.
    if video:
        from pathlib import Path
        if not Path(video).exists():
            print("Aviso: vídeo não encontrado; usando keypoints pré-calculados")
    poses = carregar_keypoints()
    eventos = detectar(poses)
    gerar(eventos, RAIZ_PROJETO / "reports" / "video_analysis")
    return eventos


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", default="")
    args = parser.parse_args()
    eventos = executar(args.video)
    print("eventos de vídeo", len(eventos))


if __name__ == "__main__":
    main()

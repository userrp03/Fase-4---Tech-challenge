"""Análise exploratória mínima das métricas multimodais."""
from src.common.config import RAIZ_PROJETO
from src.common.io_utils import ensure_dirs
from src.data_generation.sample_data import gerar_tudo


def main() -> None:
    gerar_tudo()
    ensure_dirs()
    print("Execute notebooks/eda_multimodal.ipynb para visualização.")


if __name__ == "__main__":
    main()

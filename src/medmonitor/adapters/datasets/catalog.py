"""Lista dos datasets que podem ser baixados.

Um dataset só entra aqui depois de a URL de download ser verificada. Cada etapa seguinte
do plano adiciona o seu (acelerômetro, VOICED, AudioSet...).
"""

# permite usar tipos como "str | None" sem problemas de ordem de definição
from __future__ import annotations

# dataclass: cria classes simples só para guardar dados
from dataclasses import dataclass

# endereço base de todos os arquivos do PhysioNet
_PHYSIONET_FILES = "https://physionet.org/files"


# frozen: não deixa alterar depois de criado; slots: usa menos memória
@dataclass(frozen=True, slots=True)
class DatasetSpec:
    """Onde o dataset está e para que ele serve."""

    # nome curto, usado no comando e na pasta
    name: str
    # nome completo, para mostrar na listagem
    title: str
    # endereço da pasta do dataset (tem que terminar com "/")
    base_url: str
    # licença de uso
    license: str
    # para que o projeto usa esse dataset
    used_for: str
    # nome do arquivo com a lista de arquivos e seus SHA-256
    manifest_name: str = "SHA256SUMS.txt"
    # pastas baixadas por padrão (vazio = o dataset todo); use --full para baixar tudo
    default_only: tuple[str, ...] = ()
    # quantos registros baixar por padrão (None = todos); datasets grandes usam um subconjunto
    default_limit_records: int | None = None
    # arquivos com defeito conhecido no servidor (ex: chegam vazios), ignorados no download
    skip_files: tuple[str, ...] = ()

    @property
    def manifest_url(self) -> str:
        # junta o endereço base com o nome do manifesto
        return f"{self.base_url}{self.manifest_name}"


# todos os datasets disponíveis, achados pelo nome
CATALOG: dict[str, DatasetSpec] = {
    "mimic-iv-demo": DatasetSpec(
        name="mimic-iv-demo",
        title="MIMIC-IV Clinical Database Demo 2.2 (100 patients, open access)",
        base_url=f"{_PHYSIONET_FILES}/mimic-iv-demo/2.2/",
        license="ODbL 1.0",
        used_for="vital signs, prescriptions and clinical evolution (stage 1)",
    ),
    "wearable-exercise-frailty": DatasetSpec(
        name="wearable-exercise-frailty",
        title="Wearable signals during exercise, frail patients after heart surgery (2.5 GB full)",
        base_url=f"{_PHYSIONET_FILES}/wearable-exercise-frailty/1.0.0/",
        license="CC BY-NC-SA 4.0",
        used_for="patient movement patterns from the accelerometer (stage 1)",
        # só o acelerômetro (~2.2 GB no total) e 8 registros (~107 MB, 5 pacientes)
        default_only=("acc/",),
        default_limit_records=8,
        # o servidor entrega LICENSE.txt com 0 bytes (o SHA-256 do manifesto não bate);
        # a licença (CC BY-NC-SA 4.0) está registrada acima e na página do dataset
        skip_files=("LICENSE.txt",),
    ),
}

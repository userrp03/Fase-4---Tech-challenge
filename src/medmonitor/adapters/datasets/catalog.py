"""Registry of downloadable datasets.

A dataset is registered here only after its download URL has been verified. Each later
stage of the plan adds its own entry (wearable accelerometry, VOICED, AudioSet...).
"""

from __future__ import annotations

from dataclasses import dataclass

_PHYSIONET_FILES = "https://physionet.org/files"


@dataclass(frozen=True, slots=True)
class DatasetSpec:
    """Where a dataset lives and what it is used for."""

    name: str
    title: str
    base_url: str  # must end with "/"
    license: str
    used_for: str
    manifest_name: str = "SHA256SUMS.txt"

    @property
    def manifest_url(self) -> str:
        return f"{self.base_url}{self.manifest_name}"


CATALOG: dict[str, DatasetSpec] = {
    "mimic-iv-demo": DatasetSpec(
        name="mimic-iv-demo",
        title="MIMIC-IV Clinical Database Demo 2.2 (100 patients, open access)",
        base_url=f"{_PHYSIONET_FILES}/mimic-iv-demo/2.2/",
        license="ODbL 1.0",
        used_for="vital signs, prescriptions and clinical evolution (stage 1)",
    ),
}

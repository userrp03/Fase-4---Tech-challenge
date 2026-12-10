"""Garante a regra de dependência entre as camadas, lendo os imports de cada módulo."""

# permite usar tipos como "str | None" sem problemas de ordem de definição
from __future__ import annotations

# ast: lê o código Python como uma árvore, sem executar
import ast

# sys: usado para saber quais módulos são da biblioteca padrão
import sys

# Path: representa caminhos de pasta/arquivo de forma segura
from pathlib import Path

# pytest: framework de testes
import pytest

# pasta "src" do projeto (sobe duas pastas a partir deste arquivo)
SRC = Path(__file__).resolve().parents[2] / "src"
# nome do pacote principal
PACKAGE = "medmonitor"

# camada -> camadas que ela pode importar (além dela mesma)
ALLOWED: dict[str, set[str]] = {
    "domain": set(),
    "ports": {"domain"},
    "application": {"domain", "ports"},
    "config": set(),
    "adapters": {"domain", "ports", "config"},
    "interfaces": {"domain", "ports", "application", "adapters", "config"},
}


def _modules(layer: str) -> list[Path]:
    # lista todos os arquivos .py da camada, em ordem
    return sorted((SRC / PACKAGE / layer).rglob("*.py"))


def _imported_modules(path: Path) -> list[str]:
    """Nomes completos importados por ``path`` (imports relativos também são resolvidos)."""
    # partes do caminho do módulo, ex: ["medmonitor", "config", "settings"]
    module_parts = [*path.relative_to(SRC).with_suffix("").parts]
    # pacote onde o arquivo está (tira o nome do próprio arquivo)
    package_parts = module_parts[:-1]
    names: list[str] = []
    # anda por todos os nós da árvore do código
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        # "import x": guarda o nome de cada módulo
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        # "from x import y": guarda o módulo x
        elif isinstance(node, ast.ImportFrom):
            # level > 0 é import relativo (com pontos): transforma em nome completo
            if node.level:
                base = package_parts[: len(package_parts) - (node.level - 1)]
                names.append(".".join([*base, *([node.module] if node.module else [])]))
            elif node.module:
                names.append(node.module)
    return names


def test_layers_exist() -> None:
    # todas as camadas da regra precisam existir como pasta
    assert set(ALLOWED) <= {p.name for p in (SRC / PACKAGE).iterdir() if p.is_dir()}


# roda este teste uma vez para cada camada
@pytest.mark.parametrize("layer", sorted(ALLOWED))
def test_layer_only_imports_allowed_layers(layer: str) -> None:
    violations: list[str] = []
    for path in _modules(layer):
        for name in _imported_modules(path):
            parts = name.split(".")
            # ignora o que não é do nosso pacote
            if parts[0] != PACKAGE or len(parts) < 2:
                continue
            # camada que está sendo importada
            target = parts[1]
            # erro: importou outra camada que não está na lista permitida
            if target in ALLOWED and target != layer and target not in ALLOWED[layer]:
                violations.append(f"{path.relative_to(SRC)} imports {name}")
    # sem violações, o teste passa
    assert not violations, "dependency rule violated:\n" + "\n".join(violations)


def test_domain_depends_only_on_the_standard_library() -> None:
    violations: list[str] = []
    for path in _modules("domain"):
        for name in _imported_modules(path):
            # primeira parte do nome, ex: "pydantic" em "pydantic.fields"
            root = name.split(".")[0]
            # erro: não é da biblioteca padrão nem do nosso pacote
            if root not in sys.stdlib_module_names and root != PACKAGE:
                violations.append(f"{path.relative_to(SRC)} imports {name}")
    assert not violations, "domain must be pure Python:\n" + "\n".join(violations)

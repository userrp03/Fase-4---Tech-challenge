"""Enforce the dependency rule between layers by reading the imports of every module."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[2] / "src"
PACKAGE = "medmonitor"

# layer -> layers it is allowed to import (besides itself)
ALLOWED: dict[str, set[str]] = {
    "domain": set(),
    "ports": {"domain"},
    "application": {"domain", "ports"},
    "config": set(),
    "adapters": {"domain", "ports", "config"},
    "interfaces": {"domain", "ports", "application", "adapters", "config"},
}


def _modules(layer: str) -> list[Path]:
    return sorted((SRC / PACKAGE / layer).rglob("*.py"))


def _imported_modules(path: Path) -> list[str]:
    """Absolute dotted names imported by ``path`` (relative imports are resolved)."""
    module_parts = [*path.relative_to(SRC).with_suffix("").parts]
    package_parts = module_parts[:-1]  # for "__init__" the package is its own folder
    names: list[str] = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package_parts[: len(package_parts) - (node.level - 1)]
                names.append(".".join([*base, *([node.module] if node.module else [])]))
            elif node.module:
                names.append(node.module)
    return names


def test_layers_exist() -> None:
    assert set(ALLOWED) <= {p.name for p in (SRC / PACKAGE).iterdir() if p.is_dir()}


@pytest.mark.parametrize("layer", sorted(ALLOWED))
def test_layer_only_imports_allowed_layers(layer: str) -> None:
    violations: list[str] = []
    for path in _modules(layer):
        for name in _imported_modules(path):
            parts = name.split(".")
            if parts[0] != PACKAGE or len(parts) < 2:
                continue
            target = parts[1]
            if target in ALLOWED and target != layer and target not in ALLOWED[layer]:
                violations.append(f"{path.relative_to(SRC)} imports {name}")
    assert not violations, "dependency rule violated:\n" + "\n".join(violations)


def test_domain_depends_only_on_the_standard_library() -> None:
    violations: list[str] = []
    for path in _modules("domain"):
        for name in _imported_modules(path):
            root = name.split(".")[0]
            if root not in sys.stdlib_module_names and root != PACKAGE:
                violations.append(f"{path.relative_to(SRC)} imports {name}")
    assert not violations, "domain must be pure Python:\n" + "\n".join(violations)

"""The dependency is one way (AHA-0024): ahabase.llm imports the standard library,
the package and its declared dependencies - never a method (structural, AHA-0039)."""

from __future__ import annotations

import ast
from pathlib import Path

LLM = Path(__file__).resolve().parents[2] / "src" / "ahabase" / "llm"


def imported_names(tree: ast.AST):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name
        elif isinstance(node, ast.ImportFrom):
            yield ("." * node.level) + (node.module or "")


def test_no_module_imports_outside_stdlib_package_and_declared():
    import sys

    allowed = {"ahabase", "yaml"}  # the one third-party dependency the llm modules use
    offenders = []
    for file in sorted(LLM.glob("*.py")):
        for name in imported_names(ast.parse(file.read_text(encoding="utf-8"))):
            top = name.split(".")[0]
            if top and top not in sys.stdlib_module_names and top not in allowed:
                offenders.append((file.name, name))
    assert not offenders, offenders


def test_relative_imports_stay_inside_the_package():
    for file in sorted(LLM.glob("*.py")):
        for name in imported_names(ast.parse(file.read_text(encoding="utf-8"))):
            if name.startswith(".."):
                assert name.split(".")[2] in ("config", "safe", ""), (file.name, name)

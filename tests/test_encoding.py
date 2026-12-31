"""Text I/O names its encoding, on every OS (AHA-0043).

Windows reads and writes a file, and a text-mode pipe, in the locale code
page (cp1252) unless the call names an encoding; the runner's marks do not
exist there. Two guards hold it: this static census of the package (every
call, executed or not) and the suite itself, which the CI runs with
``-X warn_default_encoding -W error::EncodingWarning`` on every push - an
implicit encoding fails on Linux before it reaches the Windows lane.

Capability: platform-dispatch
"""

from __future__ import annotations

import ast
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "src" / "ahabase"
SUBPROCESS = {"run", "Popen", "check_output", "check_call", "call"}


def _true(node: ast.AST | None) -> bool:
    return isinstance(node, ast.Constant) and node.value is True


def implicit(source: str) -> list[int]:
    """Lines of text-mode calls that leave the encoding to the locale."""
    lines = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", None)
        keywords = {k.arg: k.value for k in node.keywords}
        if "encoding" in keywords or None in keywords:
            continue
        if name == "read_text" and not node.args:
            lines.append(node.lineno)
        elif name == "write_text" and len(node.args) < 2:
            lines.append(node.lineno)
        elif name == "open" and isinstance(func, ast.Name):
            mode = node.args[1] if len(node.args) > 1 else keywords.get("mode")
            if not (isinstance(mode, ast.Constant) and "b" in str(mode.value)):
                lines.append(node.lineno)
        elif name in SUBPROCESS and (_true(keywords.get("text"))
                                     or _true(keywords.get("universal_newlines"))):
            lines.append(node.lineno)
    return lines


def test_every_text_call_in_the_package_names_its_encoding() -> None:
    found = {path.relative_to(ROOT).as_posix(): implicit(path.read_text(encoding="utf-8"))
             for path in sorted(PACKAGE.rglob("*.py"))}
    assert {k: v for k, v in found.items() if v} == {}


def test_the_census_sees_each_implicit_form() -> None:
    planted = ("p.read_text()\np.write_text(s)\nopen(f)\nopen(f, 'w')\n"
               "subprocess.run(c, text=True)\nsubprocess.Popen(c, universal_newlines=True)\n")
    assert implicit(planted) == [1, 2, 3, 4, 5, 6]
    named = ("p.read_text(encoding='utf-8')\np.write_text(s, encoding='utf-8')\n"
             "open(f, 'rb')\nopen(f, encoding='utf-8')\nsubprocess.run(c, text=True, encoding='utf-8')\n"
             "subprocess.run(c, capture_output=True)\n")
    assert implicit(named) == []


def test_the_cli_writes_utf8_into_a_pipe_whatever_the_locale(tmp_path: Path) -> None:
    """A child with a cp1252 stdio (the Windows pipe default) prints the
    runner's marks; without the entry's UTF-8 streams it would crash."""
    tests = tmp_path / "_grid4d" / "story" / "DEMO-0001-tests.md"
    tests.parent.mkdir(parents=True)
    tests.write_text("# DEMO-0001-tests\n\n## Definition\n\n```yaml\ntests: [\n```\n",
                     encoding="utf-8")
    env = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONPATH": str(ROOT / "src")}
    run = subprocess.run([sys.executable, "-m", "ahabase", "story", "test", str(tests)],
                         capture_output=True, encoding="utf-8", env=env, timeout=60)
    assert "Traceback" not in run.stderr, run.stderr
    assert "✗ DEMO-0001-tests.md: tests definition does not parse" in run.stdout, run.stdout

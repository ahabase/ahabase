"""Text I/O names its encoding, on every OS (AHA-0043).

Windows reads and writes a file, and a text-mode pipe, in the locale code
page (cp1252) unless the call names an encoding; the runner's marks do not
exist there. Three guards hold it: this static census of the package's file
and pipe calls (every call, executed or not); the child tests below for the
CLI's own stdin, stdout and stderr, which both entries reconfigure before any
command runs (a stdin read names no encoding at its call, so the census
cannot see it - review home-6547); and the suite itself, which the CI runs with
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

import pytest

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "src" / "ahabase"
SUBPROCESS = {"run", "Popen", "check_output", "check_call", "call"}
#: Module-level ``open`` functions that are not text files (``os.open``
#: returns a descriptor; an archive's ``open`` reads bytes).
MODULE_OPENS = {"os", "tarfile", "zipfile", "gzip", "bz2", "lzma"}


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
        elif name == "open" and isinstance(func, ast.Attribute) and not (
                isinstance(func.value, ast.Name) and func.value.id in MODULE_OPENS):
            # Path.open(mode) - the mode is the first argument
            mode = node.args[0] if node.args else keywords.get("mode")
            if not (isinstance(mode, ast.Constant) and "b" in str(mode.value)):
                lines.append(node.lineno)
        elif name == "fdopen":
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
               "subprocess.run(c, text=True)\nsubprocess.Popen(c, universal_newlines=True)\n"
               "p.open('w')\np.open()\nos.fdopen(fd, 'w')\n")
    assert implicit(planted) == [1, 2, 3, 4, 5, 6, 7, 8, 9]
    named = ("p.read_text(encoding='utf-8')\np.write_text(s, encoding='utf-8')\n"
             "open(f, 'rb')\nopen(f, encoding='utf-8')\nsubprocess.run(c, text=True, encoding='utf-8')\n"
             "subprocess.run(c, capture_output=True)\np.open('rb')\nos.open(p, flags)\n"
             "tarfile.open(p, 'r:gz')\nos.fdopen(fd, 'w', encoding='utf-8')\n")
    assert implicit(named) == []


#: Both doors: ``python -m ahabase`` and the console script git calls as
#: ``!ahabase safe credential`` (``ahabase.cli:main``).
ENTRIES = {
    "module": [sys.executable, "-m", "ahabase"],
    "console-script": [sys.executable, "-c",
                       "import sys; from ahabase.cli import main; sys.argv[0] = 'ahabase'; main()"],
}


@pytest.mark.parametrize("entry", sorted(ENTRIES))
def test_the_cli_reads_a_utf8_stdin_whatever_the_locale(entry: str) -> None:
    """git writes a credential request as UTF-8; a cp1252 stdin cannot decode
    its 0x9d (review home-6547). ``store`` reads the request and writes
    nothing - the safe stores nothing from git - so the probe is read-only."""
    env = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONPATH": str(ROOT / "src")}
    request = "protocol=https\nhost=example.com\npath=\u201cdev\u201d\n\n".encode("utf-8")
    run = subprocess.run(ENTRIES[entry] + ["safe", "credential", "store"], input=request,
                         capture_output=True, env=env, timeout=60)
    stderr = run.stderr.decode("utf-8", "replace")
    assert run.returncode == 0 and "Traceback" not in stderr, stderr
    assert "the safe stores nothing from git" in stderr, stderr


@pytest.mark.parametrize("entry", sorted(ENTRIES))
def test_the_cli_writes_utf8_into_a_pipe_whatever_the_locale(tmp_path: Path, entry: str) -> None:
    """A child with a cp1252 stdio (the Windows pipe default) prints the
    runner's marks; without the entry's UTF-8 streams it would crash."""
    tests = tmp_path / "_grid4d" / "story" / "DEMO-0001-tests.md"
    tests.parent.mkdir(parents=True)
    tests.write_text("# DEMO-0001-tests\n\n## Definition\n\n```yaml\ntests: [\n```\n",
                     encoding="utf-8")
    env = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONPATH": str(ROOT / "src")}
    run = subprocess.run(ENTRIES[entry] + ["story", "test", str(tests)],
                         capture_output=True, encoding="utf-8", env=env, timeout=60)
    assert "Traceback" not in run.stderr, run.stderr
    assert "✗ DEMO-0001-tests.md: tests definition does not parse" in run.stdout, run.stdout

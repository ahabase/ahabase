"""The engine's path variables reach the row's shell in POSIX form (AHA-0043).

The row runs under a POSIX shell on every OS; a native Windows path
(``C:\\Users\\...``) loses its backslashes there - the Windows lane measured
``C:UsersrunneradminAppData...`` for ``{workspace}``. Forward slashes are
read the same by Git for Windows' shell and by Python.

Capability: story-test-runner
"""

from __future__ import annotations

from pathlib import PureWindowsPath

from ahabase.story_tests import command


def test_a_windows_anchor_is_written_with_forward_slashes(monkeypatch) -> None:
    monkeypatch.setattr(command, "get_workspace_dir",
                        lambda: PureWindowsPath(r"C:\Users\runner\ws"))
    wiki = PureWindowsPath(r"C:\Users\runner\ws\demo\_grid4d")
    expanded = command.expand_variables("echo ran >> {workspace}/log && ls {wiki}", wiki)
    assert expanded == "echo ran >> C:/Users/runner/ws/log && ls C:/Users/runner/ws/demo/_grid4d"


def test_a_callers_variable_is_its_own(monkeypatch) -> None:
    """The caller's mapping is replaced as given - its form is the caller's."""
    expanded = command.expand_variables("{x}", None, {"{x}": r"a\b"})
    assert expanded == r"a\b"

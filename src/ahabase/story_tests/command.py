"""The command a tests row runs: the variable expansion and the two frames.

Implements: implementation-story-test-runner-blueprint
Blueprint: implementation-story-test-runner-blueprint

Capability: story-test-runner
"""

from __future__ import annotations

import shutil
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Optional

from ..config import get_workspace_dir


def variable_values(wiki_path: Optional[Path],
                    variables: Optional[Mapping[str, str]] = None) -> dict[str, str]:
    """``{name}`` -> value: the engine's two, then the caller's.

    Capability: story-test-runner

    ``{workspace}`` (the workspace root) and ``{wiki}`` (the tests file's
    ``_grid4d`` anchor) are the engine's; a caller's mapping adds its own
    names and may override these two. Replacement runs in this order.
    The engine's two are written with forward slashes: the row runs under
    a POSIX shell on every OS, and a native Windows path loses its
    backslashes to the shell's quoting (AHA-0043, measured on the Windows
    lane); Git for Windows' shell and Python both take ``C:/...``.
    """
    values = {
        "{workspace}": get_workspace_dir().as_posix(),
        "{wiki}": wiki_path.as_posix() if wiki_path else "",
    }
    values.update(variables or {})
    return values


def expand_variables(command: str, wiki_path: Optional[Path] = None,
                     variables: Optional[Mapping[str, str]] = None) -> str:
    """The command with every known ``{name}`` replaced literally.

    Capability: story-test-runner

    A literal replacement, never a format call: shell ``${x}`` and awk
    ``{print}`` tokens survive, an unknown ``{name}`` stays as written.
    """
    result = command
    for var, value in variable_values(wiki_path, variables).items():
        result = result.replace(var, value)
    return result


def shell_script(command: str, pipefail: bool) -> tuple[str, Optional[str]]:
    """(script, shell executable) the row runs under.

    Capability: story-test-runner

    sh returns the LAST line's exit code, so a red leg followed by an
    echo marker would pass. Fail closed: ``set -e`` aborts at the first
    failing leg; deliberate failure probes keep working in the sh
    condition contexts (||, &&, if) which set -e does not fire on.
    ``set -e`` does not see a failing pipeline stage; a file that opts
    in (``pipefail: true``) runs under bash with pipefail. A truncating
    consumer (``producer | head -1``) kills its producer with SIGPIPE,
    which pipefail reports as 141 - in such a file write it as
    ``head -1 < <(producer)``, whose producer status does not count (a
    producer failure must then be checked separately).
    """
    if pipefail:
        return "set -eo pipefail\n" + command, "/bin/bash"
    return "set -e\n" + command, None


def frame_argv(script: str, shell: Optional[str]) -> list[str]:
    """The argv a frame runs: ``[shell, "-c", script]``.

    Capability: story-test-runner

    On POSIX exactly what ``subprocess.run(script, shell=True,
    executable=shell)`` runs (``/bin/sh`` when no shell is named). Windows
    has no ``/bin``: the frame's shell is the ``sh`` / ``bash`` on PATH
    (Git for Windows ships both); none raises ``FileNotFoundError``,
    which the row reports as its execution error.
    """
    path = shell or "/bin/sh"
    if sys.platform == "win32":
        found = shutil.which(Path(path).name)
        if found is None:
            raise FileNotFoundError(f"no {Path(path).name} on PATH for the row's frame")
        path = found
    return [path, "-c", script]

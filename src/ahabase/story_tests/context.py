"""Where a row runs and what its failure shows: the tree-root cwd, the output detail.

Implements: implementation-story-test-runner-blueprint
Blueprint: implementation-story-test-runner-blueprint

Capability: story-test-runner
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Optional

from .spec import TestSpec


def grid_anchor(file_path: Path) -> Optional[Path]:
    """The nearest ``_grid4d`` directory holding a tests file, or None.

    Capability: story-test-runner
    """
    for parent in Path(file_path).resolve().parents:
        if parent.name == "_grid4d":
            return parent
    return None


def tree_root(wiki_path: Optional[Path]) -> Optional[Path]:
    """The tree root of a tests file: its ``_grid4d`` anchor's parent.

    Capability: story-test-runner

    Without an anchor there is no root - the caller's cwd is inherited.
    """
    if wiki_path is not None and wiki_path.name == "_grid4d":
        return wiki_path.parent
    return None


def execution_cwd(spec: TestSpec, wiki_path: Optional[Path]) -> Optional[Path]:
    """The cwd a row runs in, anchored to the tests file's tree.

    Capability: story-test-runner

    The same file produces the same environment from any directory,
    never the invoking process's cwd. An explicit ``cwd:`` in the expect
    block overrides the anchor: relative against the tree root, absolute
    wins; without an anchor a relative override has nothing to resolve
    against and the caller's cwd is inherited.
    """
    root = tree_root(wiki_path)
    override = (spec.expect or {}).get("cwd")
    if override:
        p = Path(str(override)).expanduser()
        if p.is_absolute():
            return p
        if root is not None:
            return (root / p).resolve()
        return None
    return root


EXIT_127_HINT = (
    "exit 127: interpreter or command not found under the runner's sh - "
    "use an explicit interpreter path (the tree's .venv/bin/python) or a "
    "caller variable for it"
)


def failure_detail(result: subprocess.CompletedProcess,
                   max_lines: int = 5, head_lines: int = 2) -> str:
    """Captured output lines for a FAIL message: the first and the last.

    Capability: story-test-runner

    The bounded output rides the failure message, so diagnosis needs no
    manual re-run (which may pass and destroy the evidence); the first
    lines keep a traceback's root cause, the middle is counted.
    """
    chunks = []
    for label, text in (("stdout", result.stdout), ("stderr", result.stderr)):
        lines = [ln for ln in (text or "").strip().splitlines() if ln.strip()]
        if not lines:
            continue
        if len(lines) > head_lines + max_lines:
            middle = len(lines) - head_lines - max_lines
            shown = (lines[:head_lines] + [f"... ({middle} lines omitted)"]
                     + lines[-max_lines:])
        else:
            shown = lines
        body = "\n".join(f"  {ln}" for ln in shown)
        chunks.append(f"{label}:\n{body}")
    if not chunks:
        return ""
    return "--- captured output ---\n" + "\n".join(chunks)

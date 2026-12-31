"""The Execution table of a tests file, written from a run, and its ``Run at`` stamp.

Implements: implementation-story-test-runner-blueprint
Blueprint: implementation-story-test-runner-blueprint

Capability: story-test-runner
"""

from __future__ import annotations

import re
import subprocess
from datetime import date
from pathlib import Path

from .spec import TestResult

# ``[ \t]*``, not ``\s*``: under MULTILINE ``\s*$`` reaches past the newline,
# and a replacement then swallows the blank line after the stamp (AHA-0042).
RUN_AT_RE = re.compile(r"^Run at ([0-9a-f]{7,40})[ \t]*$", re.MULTILINE)


def head_sha(path: Path) -> str | None:
    """The git HEAD of the checkout holding ``path``, or None outside git.

    Capability: story-test-runner
    """
    try:
        r = subprocess.run(["git", "-C", str(Path(path).parent), "rev-parse", "HEAD"],
                           capture_output=True, text=True, timeout=10, encoding="utf-8")
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def stamp_run_at(content: str, sha: str | None) -> str:
    """Write or replace the ``Run at <sha>`` line under the Execution table.

    Capability: story-test-runner

    The one writer of that line: the run records the commit it saw, so
    a later reader can tell whether the table still describes the tree.
    """
    if not sha:
        return content
    line = f"Run at {sha}"
    if RUN_AT_RE.search(content):
        return RUN_AT_RE.sub(line, content, count=1)
    exec_match = re.search(r"^## Execution\s*$", content, re.MULTILINE)
    if not exec_match:
        return content
    after = content[exec_match.end():]
    nxt = re.search(r"^## ", after, re.MULTILINE)
    cut = exec_match.end() + (nxt.start() if nxt else len(after))
    head, tail = content[:cut].rstrip("\n"), content[cut:]
    return f"{head}\n\n{line}\n" + ("\n" + tail if tail else "")


def tests_freshness(tests_path: Path, story: str) -> tuple[str, str]:
    """``("fresh"|"stale"|"unknown", detail)`` of a story's Execution table.

    Capability: story-test-runner

    Compares the recorded ``Run at <sha>`` with the checkout that holds
    the tests file: tracked changes against that sha (uncommitted edits
    count) and untracked files, outside the story's own documents.
    Coarse on purpose: any such change reads stale.
    """
    try:
        m = RUN_AT_RE.search(Path(tests_path).read_text(encoding="utf-8"))
    except OSError as exc:
        return "unknown", type(exc).__name__
    if not m:
        return "unknown", "no Run at line"
    sha, cwd = m.group(1), str(Path(tests_path).parent)

    def git(*args):
        r = subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, timeout=10, encoding="utf-8")
        if r.returncode:
            raise RuntimeError((r.stderr or "git failed").strip().splitlines()[0][:80])
        return [p for p in r.stdout.split("\0") if p]   # -z: a path with a space stays whole
    try:
        # both relative to the repository root, whatever folder holds the tests file
        diff = git("diff", "--name-only", "-z", sha, "--", ":/")
        untracked = git("ls-files", "-z", "--others", "--exclude-standard", "--full-name", "--", ":/")
    except (OSError, subprocess.TimeoutExpired) as exc:
        return "unknown", type(exc).__name__
    except RuntimeError as exc:
        return "unknown", str(exc)
    # the story's own documents: an EXACT set of four names in a story
    # folder - a suite script tests/<STORY>-x-tests.py shares the prefix
    # and must read stale when it changes
    own = {f"{story}.md", f"{story}-tests.md", f"{story}-knowledge-map.md", f"{story}-artifact-map.md"}

    def is_own(path: str) -> bool:
        p = Path(path)
        return p.name in own and p.parent.name in ("story", "history")
    outside = [p for p in diff + untracked if not is_own(p)]
    if outside:
        return "stale", f"changed since {sha[:8]}: {outside[0]}"
    return "fresh", sha[:8]


_ROW = re.compile(r"^\|\s*(\S+)\s*\|\s*([^|]*)\s*\|.*\|$")


def update_execution_table(file_path: Path, results: list[TestResult]) -> None:
    """Flip the Execution table's cells to a run's results and stamp the head.

    Capability: story-test-runner

    Writes only when something changed (a cell, a missing row, a new
    HEAD), so a writer reacting to the file's own change does not loop.
    A row whose test has no table row gets one, after the last row.
    """
    content = file_path.read_text(encoding="utf-8")
    today = date.today().isoformat()
    result_map = {r.name: r for r in results}

    exec_match = re.search(r"^## Execution\s*$", content, re.MULTILINE)
    if not exec_match:
        return
    after_exec = content[exec_match.end():]
    next_section = re.search(r"^## ", after_exec, re.MULTILINE)
    table_end_pos = next_section.start() if next_section else len(after_exec)
    table_section = after_exec[:table_end_pos]

    new_lines = []
    seen: set[str] = set()
    for line in table_section.split("\n"):
        row_match = _ROW.match(line)
        if row_match and row_match.group(1) not in ("Test", "------", "---"):
            test_name = row_match.group(1)
            current_status = row_match.group(2).strip()
            seen.add(test_name)
            if test_name in result_map:
                new_status = "✅" if result_map[test_name].passed else "❌"
                if current_status != new_status:
                    new_lines.append(f"| {test_name} | {new_status} | {today} |")
                    continue
        new_lines.append(line)

    missing = [r for r in results if r.name not in seen]
    if missing:
        last_row = max((i for i, l in enumerate(new_lines) if l.startswith("|")),
                       default=None)
        added = [f"| {r.name} | {'✅' if r.passed else '❌'} | {today} |"
                 for r in missing]
        if last_row is None:  # no table at all: header first
            added = ["", "| Test | Result | Date |", "|------|--------|------|"] + added
            last_row = 0
        new_lines[last_row + 1:last_row + 1] = added

    new_content = stamp_run_at(
        content[:exec_match.end()] + "\n".join(new_lines) + after_exec[table_end_pos:],
        head_sha(file_path))
    if new_content == content:
        return
    file_path.write_text(new_content, encoding="utf-8")

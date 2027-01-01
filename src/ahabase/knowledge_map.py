"""A story's knowledge map: the record of the knowledge the story consumed,
updated and created.

Three writers, one row function:

- ``record`` - the row ``- [Name](Name) (Role)`` into the map's
  ``## Consumed`` / ``## Updated`` / ``## Created`` section. The dedupe is
  action-aware: a stronger action moves the row into its section
  (Consumed < Updated < Created - a read then an edit is an edit, the
  first write stays the ceiling), a weaker or equal one is a duplicate.
  The pattern template's placeholder row (``- {DOC} ...``) leaves a
  section with its first real row; nothing else in the map changes.
- ``hook`` - an agent session's tool event (the PostToolUse JSON on
  stdin, ``ahabase story record``): Read is Consumed, Write Created, Edit
  Updated, a shell command's knowledge documents Consumed. The story is
  the one the calling tree's branch names (``feature/<STORY>-<slug>``);
  the map is that tree's own. A document is recorded only when it is a
  ``.md`` under ``_grid4d`` of the SAME repository (its git common dir is
  the story tree's) - another repository's document never enters the map
  - and, unless it is a generated page, only when the story tree holds
  it at the same path, so every row resolves where the map lives. The
  story's own document and the story maps are never recorded; a
  completed story's map is frozen.
- ``reconcile`` - the Created and Updated sections derived from git at
  completion: the story's own commits one at a time, each document's net
  state (an add then a delete vanishes, a pure rename adds nothing), the
  missing rows written through ``record``. Consumed is never derived -
  what a session read is not in git.

The writes of one map are serialized by a lock file in the repository's
common git directory (never in status, never in history).

Implements: implementation-knowledge-map-blueprint
Blueprint: implementation-knowledge-map-blueprint

Capability: knowledge-map-logging
"""

from __future__ import annotations

import contextlib
import re
import subprocess
import sys
from pathlib import Path

from filelock import Timeout

from .epic import EpicError, load

if sys.platform == "win32":
    from . import _win as _platform
else:
    from . import _posix as _platform

CONSUMED, UPDATED, CREATED = "Consumed", "Updated", "Created"
ACTIONS = (CONSUMED, UPDATED, CREATED)
RANK = {CONSUMED: 0, UPDATED: 1, CREATED: 2}

#: The agent tools whose events name a document, and what each does to it.
TOOL_ACTIONS = {"Read": CONSUMED, "Write": CREATED, "Edit": UPDATED, "Bash": CONSUMED}

#: A story map's name - never recorded (the story's own record).
STORY_MAP_RE = re.compile(r"[A-Z][A-Z0-9]*(?:-[A-Z][A-Z0-9]*)*-\d+-(?:knowledge|artifact)-map")

#: The pattern template's placeholder row.
PLACEHOLDER_RE = re.compile(r"^- \{DOC\}")

_LOCK_TIMEOUT = 10.0  # a hook never hangs a session


class MapError(Exception):
    """A knowledge-map question that has no answer; the message names why."""


def role(name: str, path: str = "") -> str:
    """The row's kind: a generated page, a rule, a check or an entry."""
    if "_generated" in Path(path).parts:
        return "Generated"
    if name.endswith(("-blueprint", "-mapping")):
        return "Rule"
    if name.endswith("-tests"):
        return "Check"
    return "Entry"


def _row_name(line: str) -> str | None:
    match = re.match(r"^- \[([^\]]+)\]\(", line)
    return match.group(1) if match else None


def _section_of(lines: list[str], name: str) -> str | None:
    """The action section holding the row for ``name``, else None."""
    current = None
    for line in lines:
        if line.startswith("## "):
            heading = line[3:].strip()
            current = heading if heading in ACTIONS else None
        elif current and _row_name(line) == name:
            return current
    return None


def _has_row(lines: list[str], name: str) -> bool:
    return any(_row_name(line) == name for line in lines)


def _insert(lines: list[str], action: str, row: str) -> list[str]:
    """The row at the end of the action's section (created at the end of
    the map when absent), the section's placeholder row dropped."""
    start = next((i for i, line in enumerate(lines)
                  if line.startswith("## ") and line[3:].strip() == action), None)
    if start is None:
        while lines and not lines[-1].strip():
            lines.pop()
        return lines + ["", f"## {action}", "", row]
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")),
               len(lines))
    body = [line for line in lines[start + 1:end] if not PLACEHOLDER_RE.match(line)]
    while body and not body[-1].strip():
        body.pop()
    tail = [""] if end < len(lines) else []
    return lines[:start + 1] + (body or [""]) + [row] + tail + lines[end:]


def record(km_path: Path, name: str, action: str, kind: str) -> bool:
    """Write the row for ``name`` under ``action``; True when the map changed.

    A row already in an action section at the same or a stronger action is
    a duplicate; a weaker one moves. A row outside the action sections is a
    duplicate for a read and moves for a write."""
    if action not in RANK:
        raise MapError(f"no action {action!r} - one of {', '.join(ACTIONS)}")
    text = km_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    held = _section_of(lines, name)
    if held is not None:
        if RANK[action] <= RANK[held]:
            return False
    elif _has_row(lines, name) and action == CONSUMED:
        return False
    lines = [line for line in lines if _row_name(line) != name]
    lines = _insert(lines, action, f"- [{name}]({name}) ({kind})")
    km_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return True


def _git(cwd: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True,
                            encoding="utf-8")
    if result.returncode != 0:
        raise MapError(f"git {args[0]} failed in {cwd}: {result.stderr.strip()[:200]}")
    return result.stdout.strip()


def _common_dir(cwd: Path) -> Path:
    return Path(_git(cwd, "rev-parse", "--path-format=absolute", "--git-common-dir")).resolve()


def story_of(tree: Path) -> tuple[Path, str]:
    """The story tree (the calling tree's top level) and the story its
    branch names; a tree on no story branch has no story."""
    top = Path(_git(tree, "rev-parse", "--show-toplevel")).resolve()
    try:
        epic = load(top)
    except EpicError as error:
        raise MapError(f"{top} is not an Epic: {error}") from None
    branch = _git(top, "branch", "--show-current")
    match = re.fullmatch(rf"feature/({re.escape(epic.story_prefix)}-[0-9]+)(?:-.*)?", branch)
    if not match:
        raise MapError(f"the branch '{branch or '(detached head)'}' names no story of {epic.name}")
    return top, match.group(1)


def map_path(tree: Path, story: str) -> Path:
    """The story's live map; a completed story's map is frozen."""
    story_dir = tree / "_grid4d" / "story"
    km = story_dir / f"{story}-knowledge-map.md"
    if not km.is_file():
        raise MapError(f"{story} has no knowledge map in {story_dir}")
    doc = story_dir / f"{story}.md"
    if doc.is_file() and re.search(r"^\*\*Status:\*\*\s*completed\b",
                                   doc.read_text(encoding="utf-8"), re.MULTILINE):
        raise MapError(f"{story} is completed - its map is frozen")
    return km


def _document(path: Path, tree: Path, story: str) -> tuple[str, str]:
    """The name and kind of a recordable document, else MapError naming why."""
    if path.suffix != ".md":
        raise MapError(f"{path.name} is not a knowledge document")
    if not path.is_file():
        raise MapError(f"{path} is not a file")
    if _common_dir(path.parent) != _common_dir(tree):
        raise MapError(f"{path} belongs to another repository")
    rel = path.relative_to(Path(_git(path.parent, "rev-parse", "--show-toplevel")).resolve())
    if not rel.parts or rel.parts[0] != "_grid4d":
        raise MapError(f"{rel.as_posix()} is not under _grid4d")
    name = path.stem
    if name == story or STORY_MAP_RE.fullmatch(name):
        raise MapError(f"{name} is the story's own record")
    kind = role(name, rel.as_posix())
    if kind != "Generated" and not (tree / rel).is_file():
        raise MapError(f"{rel.as_posix()} is not in the story tree - "
                       "its row would not resolve there")
    return name, kind


# A .md knowledge path inside a command line - absolute or relative, either
# separator, a drive letter's colon (C:\...); stops at whitespace and shell
# metacharacters. A ':' directly before the path (git's REV:path) excludes
# it: it names a revision, not the tree.
_MD_IN_COMMAND = re.compile(
    r"(?<![:\w/\\.-])((?:(?:[A-Za-z]:)?[^\s'\"`;|&()<>\[\]*$:]*[/\\])?"
    r"_grid4d[/\\][^\s'\"`;|&()<>\[\]*$:]+\.md)")
# any relative .md token (a bare name, ../x.md); kept only when it
# resolves into a _grid4d folder
_ANY_MD = re.compile(r"(?<![:\w/\\.~-])([^\s'\"`;|&()<>\[\]*$:]+\.md)(?![\w.])")
_GRID4D_PART = re.compile(r"_grid4d[/\\]")


def shell_paths(command: str, cwd: str | None) -> list[Path]:
    """The existing knowledge documents a shell command names.

    Relative spellings resolve against ``cwd``, moved by a leading
    ``cd DIR &&``; ``$HOME`` is the one variable resolved. Order kept,
    duplicates dropped."""
    command = re.sub(r"\$\{HOME\}|\$HOME(?![A-Za-z0-9_])", lambda _m: str(Path.home()),
                     command or "")
    base = Path(cwd) if cwd else None
    move = re.match(r"\s*cd\s+(\S+)\s*(?:&&|;)", command)
    if move:
        target = Path(move.group(1).strip("'\"")).expanduser()
        base = target if target.is_absolute() else (base / target if base else None)
    raws = list(_MD_IN_COMMAND.findall(command))
    if base is not None:
        raws += [raw for raw in _ANY_MD.findall(command)
                 if not _GRID4D_PART.search(raw) and not raw.startswith(("/", "\\", "~"))]
    out: list[Path] = []
    for raw in raws:
        path = Path(raw).expanduser()
        if not path.is_absolute():
            if base is None:
                continue
            path = base / path
        try:
            path = path.resolve()
        except OSError:
            continue
        if "_grid4d" in path.parts and path.is_file() and path not in out:
            out.append(path)
    return out


def hook(event: dict) -> list[str]:
    """Record one tool event; one line per document, what was written or why not."""
    tool = event.get("tool_name") or ""
    if not isinstance(tool, str):
        raise ValueError("tool_name is not a string")
    action = TOOL_ACTIONS.get(tool)
    if action is None:
        return [f"{tool or '(no tool)'}: not a document tool"]
    tool_input = event.get("tool_input") or {}
    cwd = event.get("cwd")
    if not isinstance(tool_input, dict):
        raise ValueError("tool_input is not an object")
    for field, value in (("cwd", cwd), ("file_path", tool_input.get("file_path")),
                         ("command", tool_input.get("command"))):
        if value is not None and not isinstance(value, str):
            raise ValueError(f"{field} is not a string")
    if tool == "Bash":
        paths = shell_paths(tool_input.get("command") or "", cwd)
    elif tool_input.get("file_path"):
        given = Path(tool_input["file_path"]).expanduser()
        if not given.is_absolute() and cwd:
            given = Path(cwd) / given
        paths = [given.resolve()]
    else:
        paths = []
    if not paths:
        return [f"{tool}: names no knowledge document"]
    if not cwd:
        return [f"{tool}: the event carries no working directory"]
    tree, story = story_of(Path(cwd))
    km = map_path(tree, story)
    lines = []
    with map_lock(tree, story):
        for path in paths:
            try:
                name, kind = _document(path, tree, story)
            except MapError as error:
                lines.append(f"skipped: {error}")
                continue
            done = record(km, name, action, kind)
            lines.append(f"{'recorded' if done else 'already recorded'}: {name} ({kind}) "
                         f"as {action} in {km.name}")
    return lines


# -- reconcile: Created and Updated from git -------------------------------

def _subject_pattern(story: str) -> re.Pattern:
    """The commit subjects that name a story: ``STORY(type): ...`` and
    ``type(STORY): ...`` (the convention), ``wiki: STORY ...`` and
    ``STORY type: ...``; the id ends at a word boundary (FIX-0001 never
    matches FIX-00011)."""
    token = re.escape(story)
    return re.compile(rf"^(?:{token}\(|[a-z]+\({token}\)|wiki:\s+{token}(?![\w-])"
                      rf"|{token}\s+[a-z]+:)")


def is_knowledge_path(path: str, story: str) -> bool:
    """Authored knowledge the map records: a ``.md`` under ``_grid4d``, no
    part starting with ``_`` (generated, archive) or ``history``, not the
    story's own document or a story map."""
    p = Path(path)
    if p.suffix != ".md" or "_grid4d" not in p.parts:
        return False
    inside = p.parts[p.parts.index("_grid4d") + 1:]
    if any(part.startswith("_") or part == "history" for part in inside):
        return False
    return not (p.stem == story or STORY_MAP_RE.fullmatch(p.stem))


def _apply_change(state: dict[str, str], status: str, paths: list[str], story: str) -> None:
    """Fold one name-status line into the per-path net state. A rename is
    judged by its target: into an excluded zone the document leaves the
    record, out of one it re-enters as created; inside authored knowledge
    a pure rename adds nothing and a changed one is an update."""
    kind = status[0]
    if kind == "A":
        state[paths[0]] = CREATED
    elif kind in ("M", "T"):
        state.setdefault(paths[0], UPDATED)
    elif kind == "D":
        state.pop(paths[0], None)
    elif kind in ("R", "C"):
        old, new = paths[0], paths[1]
        carried = state.pop(old, None) if kind == "R" else state.get(old)
        if carried is None and not is_knowledge_path(old, story) and is_knowledge_path(new, story):
            carried = CREATED
        if carried is None and status[1:] not in ("", "100"):
            carried = UPDATED
        if carried is not None:
            state[new] = carried


def change_set(repo: Path, story: str, rev: str = "HEAD") -> dict[str, list[str]]:
    """``{"created": [...], "updated": [...]}`` - the story's knowledge
    documents by their net state over its own commits, taken one at a time
    in order (a range diff would carry unrelated mainline commits); a merge
    adds nothing."""
    pattern = _subject_pattern(story)
    out = _git(repo, "log", rev, "--reverse", "-M", "--name-status", "--format=C%H%x09%P%x09%s")
    state: dict[str, str] = {}
    take = False
    for line in out.splitlines():
        if line.startswith("C") and line.count("\t") >= 2 and len(line.split("\t")[0]) == 41:
            _head, parents, subject = line.split("\t", 2)
            take = len(parents.split()) <= 1 and bool(pattern.match(subject))
            continue
        if take and line.strip():
            parts = line.split("\t")
            _apply_change(state, parts[0], parts[1:], story)
    kept = {p: s for p, s in state.items() if is_knowledge_path(p, story)}
    return {"created": sorted(p for p, s in kept.items() if s == CREATED),
            "updated": sorted(p for p, s in kept.items() if s == UPDATED)}


def reconcile(tree: Path, km_path: Path, changes: dict[str, list[str]]) -> int:
    """Write the rows the map lacks (or holds under a weaker action) for
    the documents the tree holds - a document a later commit removed
    leaves no row that would not resolve; returns how many were written.
    Idempotent."""
    written = 0
    for action, paths in ((CREATED, changes["created"]), (UPDATED, changes["updated"])):
        for path in paths:
            if not (tree / path).is_file():
                continue
            name = Path(path).stem
            if record(km_path, name, action, role(name, path)):
                written += 1
    return written



@contextlib.contextmanager
def map_lock(tree: Path, story: str):
    """The map's write lock: a file in the repository's common git
    directory, one per story, released on process death; a holder that
    does not let go within the bound refuses by name."""
    try:
        with _platform.lock(_common_dir(tree) / f"ahabase-km-{story}.lock",
                            timeout=_LOCK_TIMEOUT):
            yield
    except Timeout:
        raise MapError(f"the knowledge map of {story} is locked "
                       f"(waited {_LOCK_TIMEOUT:.0f}s)") from None

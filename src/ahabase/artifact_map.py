"""A story's artifact map: the files the story changed, written at completion.

The map is ``<STORY>-artifact-map.md`` beside the story's other documents:
a ``# <STORY> Artifact Map`` title, the generated notice, then the
``## Artifacts`` section (every changed file that is not a ``.md``) and the
``## Knowledge`` section (every changed ``.md``), one row per file -
``- `<path>` (+<added> -<deleted>)`` - sorted by path, a section with no
row left out.

The rows derive from git alone: the story's own commits (the subjects that
name the story, the same convention the knowledge map reads), taken one at
a time in order - a range diff would carry unrelated mainline commits, a
merge adds nothing, the completion's own mark commit is not the story's
work. Each file's lines are the sum over those commits; a file the story
created and whose last change is a deletion leaves no row, a file it
created again is at the tip and keeps its row, a file that existed before
the story and that it deleted keeps its row (the deletion is blast radius).
A name that is not UTF-8 lands with its bytes escaped (``\\xff``).
Nothing outside git reaches the map - an untracked cache, another
session's tree, a regenerated store - so the map is the story's blast
radius and nothing else. A rename counts as the
deletion of the old path and the creation of the new one.

Implements: implementation-artifact-map-blueprint
Blueprint: implementation-artifact-map-blueprint

Capability: artifact-map
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from .knowledge_map import _subject_pattern

NOTICE = "> Auto-generated at story completion."


class ArtifactMapError(RuntimeError):
    """The story's commits cannot be read."""


def mark_subject(story: str) -> str:
    """The subject of the completion's own mark commit - never a row."""
    return f"{story}(chore): mark completed"


def changes(repo: Path, story: str, rev: str = "HEAD") -> dict[str, tuple[int | None, int | None]]:
    """``{path: (added, deleted)}`` over the story's own commits reachable
    from ``rev``; a binary file's counts are None. A file the story
    created and whose last change is a deletion is gone."""
    pattern = _subject_pattern(story)
    mark = mark_subject(story)
    counts: dict[str, tuple[int | None, int | None]] = {}
    for commit in _commits(repo, rev, "--numstat"):
        if not commit.taken(pattern, mark):
            continue
        for token in commit.body:
            added, deleted, path = token.split("\t", 2)
            before = counts.get(path, (0, 0))
            if added == "-" or before[0] is None:
                counts[path] = (None, None)
            else:
                counts[path] = (before[0] + int(added), before[1] + int(deleted))
    # a path is gone when the story created it and its LAST status is a
    # deletion - created, deleted and created again, it is at the tip
    created: set[str] = set()
    gone: set[str] = set()
    for commit in _commits(repo, rev, "--name-status"):
        if not commit.taken(pattern, mark):
            continue
        for status, path in zip(commit.body[0::2], commit.body[1::2]):
            if status == "A":
                created.add(path)
                gone.discard(path)
            elif status == "D" and path in created:
                gone.add(path)
    for path in gone:
        counts.pop(path, None)
    return counts


class _Commit:
    """One commit of a ``git log -z`` listing: its subject and the
    NUL-separated tokens of its change listing."""

    def __init__(self, subject: str) -> None:
        self.subject = subject
        self.body: list[str] = []

    def taken(self, pattern, mark: str) -> bool:
        """The story's own work: a commit whose subject names the story, the
        completion's mark commit excluded."""
        return bool(pattern.match(self.subject)) and self.subject != mark


def _commits(repo: Path, rev: str, listing: str) -> list[_Commit]:
    """The commits reachable from ``rev``, oldest first, each with its
    ``--numstat`` tokens (``added\tdeleted\tpath``) or ``--name-status``
    tokens (status, path, status, path, ...); a merge lists no change
    (``--diff-merges=off``: what it brings is the other side's work). A
    header is told apart by its shape: a numstat token starts with a digit
    or ``-``, and a name-status path is consumed by position, never tested
    as a header."""
    result = subprocess.run(
        ["git", "-C", str(repo), "log", rev, "--reverse", "--no-renames", "--diff-merges=off", "-z",
         listing, "--format=C%H%x09%s"],
        capture_output=True, text=True, encoding="utf-8", errors="backslashreplace")
    if result.returncode != 0:
        raise ArtifactMapError(f"git log failed in {repo}: {result.stderr.strip()[:200]}")
    commits: list[_Commit] = []
    expect_path = False
    for token in result.stdout.split("\0"):
        if not expect_path:
            token = token.lstrip("\n")
        if not token and not expect_path:
            continue
        if not expect_path and token.startswith("C") and "\t" in token \
                and len(token.split("\t")[0]) == 41:
            commits.append(_Commit(token.split("\t", 1)[1]))
            continue
        if not commits:
            continue
        commits[-1].body.append(token)
        if listing == "--name-status":
            expect_path = not expect_path
    return commits


def render(story: str, rows: dict[str, tuple[int | None, int | None]]) -> str:
    """The map's text for ``rows`` (``{path: (added, deleted)}``)."""
    def row(path: str) -> str:
        added, deleted = rows[path]
        stats = "binary" if added is None else f"+{added} -{deleted}"
        return f"- `{path}` ({stats})"

    own = f"{story}-artifact-map.md"
    paths = sorted(p for p in rows if Path(p).name != own)
    artifacts = [p for p in paths if not p.endswith(".md")]
    knowledge = [p for p in paths if p.endswith(".md")]
    text = [f"# {story} Artifact Map", "", NOTICE, ""]
    for heading, section in (("Artifacts", artifacts), ("Knowledge", knowledge)):
        if section:
            text += [f"## {heading}", "", *(row(p) for p in section), ""]
    if not paths:
        text += ["_The story's commits change no file._", ""]
    return "\n".join(text)


def write(repo: Path, story: str, target: Path) -> bool:
    """Write the story's artifact map to ``target``; True when the file
    changed. Idempotent: a re-run over the same commits writes nothing."""
    text = render(story, changes(repo, story))
    if target.is_file() and target.read_text(encoding="utf-8") == text:
        return False
    target.write_text(text, encoding="utf-8", newline="\n")
    return True

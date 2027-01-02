"""A story's artifact map written by the base (AHA-0048).

The rows (R1): every file the story's own commits changed, split into
Artifacts (not a ``.md``) and Knowledge (a ``.md``), each with the lines
summed over those commits - a commit that names no story, a merge and the
completion's own mark commit add nothing, nothing outside git reaches the
map. The net state (R2): a file created then deleted leaves no row, a
deleted file keeps its row, a file created again keeps its row, a rename
is a deletion and a creation, a binary file says so, a name git would
quote lands verbatim, a name that is not UTF-8 lands escaped. The completion
(R3): ``complete`` writes the map into the mark commit, a re-run writes
nothing. Each guard is pinned by a mutant.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from ahabase import artifact_map, story
from ahabase.epic import load

from test_grid4d import _write
from test_story import _git, repo  # noqa: F401 - the scratch-Epic fixture
from test_story_tests_mutants import _child, _copy

SUITE = Path(__file__)
STORY = "DEMO-0002"
ALPHA = "_grid4d/ontology/ontology-alpha-blueprint.md"
MINTED = ["_grid4d/story/DEMO-0002-knowledge-map.md", "_grid4d/story/DEMO-0002-tests.md",
          "_grid4d/story/DEMO-0002.md"]


@pytest.fixture
def wt(repo: Path) -> Path:  # noqa: F811 - the fixture imported above
    return story.create(load(repo), "map work")


def _commit(tree: Path, subject: str) -> None:
    _git(tree, "add", "-A")
    _git(tree, "commit", "-q", "-m", subject)


def _section(text: str, heading: str) -> list[str]:
    lines = text.splitlines()
    if f"## {heading}" not in lines:
        return []
    rows = []
    for line in lines[lines.index(f"## {heading}") + 1:]:
        if line.startswith("## "):
            break
        if line.strip():
            rows.append(line)
    return rows


def _paths(rows: list[str]) -> list[str]:
    return [row.split("`")[1] for row in rows]


# -- R1: the rows -------------------------------------------------------------

def test_the_rows_are_the_story_commits_and_nothing_else(wt: Path) -> None:
    _write(wt / "src/tool.py", "one\ntwo\nthree\n")
    alpha = wt / ALPHA
    alpha.write_text(alpha.read_text(encoding="utf-8") + "\nMore.\n", encoding="utf-8")
    _commit(wt, f"{STORY}(feat): the tool, alpha grows")
    _write(wt / "src/tool.py", "one\n2\nthree\nfour\n")
    _commit(wt, f"fix({STORY}): the tool again")
    # a commit that names no story is not the story's
    _write(wt / "src/other.py", "x\n")
    _commit(wt, "chore: somebody else's file")
    # nothing outside git: an untracked cache never reaches the map
    _write(wt / ".cache/nodeids", "x\n")
    text = artifact_map.render(STORY, artifact_map.changes(wt, STORY))
    assert text.startswith(f"# {STORY} Artifact Map\n\n{artifact_map.NOTICE}\n\n## Artifacts\n")
    # the lines sum over the story's commits
    assert _section(text, "Artifacts") == ["- `src/tool.py` (+5 -1)"]
    assert _paths(_section(text, "Knowledge")) == sorted([ALPHA, *MINTED])
    assert "- `_grid4d/ontology/ontology-alpha-blueprint.md` (+2 -0)" in _section(text, "Knowledge")


def test_a_merge_adds_nothing(wt: Path, repo: Path) -> None:  # noqa: F811
    _write(repo / "mainline.py", "m\n")
    _commit(repo, "chore: mainline work")
    _git(wt, "merge", "-q", "--no-ff", "-m", f"{STORY}(chore): merge main", "main")
    _write(wt / "src/tool.py", "t\n")
    _commit(wt, f"{STORY}(feat): the tool")
    rows = artifact_map.changes(wt, STORY)
    assert "mainline.py" not in rows and rows["src/tool.py"] == (1, 0)


def test_the_story_own_map_is_never_a_row(wt: Path) -> None:
    _write(wt / f"_grid4d/story/{STORY}-artifact-map.md", "# an earlier map\n")
    _commit(wt, f"{STORY}(chore): an earlier map")
    text = artifact_map.render(STORY, artifact_map.changes(wt, STORY))
    assert f"{STORY}-artifact-map.md" not in text


def test_a_story_without_changes_says_so() -> None:
    text = artifact_map.render(STORY, {})
    assert "## " not in text and "_The story's commits change no file._" in text


# -- R2: the net state --------------------------------------------------------

def test_created_then_deleted_vanishes_deleted_keeps_its_row(wt: Path) -> None:
    _write(wt / "src/tmp.py", "t\n")
    _commit(wt, f"{STORY}(feat): tmp")
    (wt / "src/tmp.py").unlink()
    (wt / ALPHA).unlink()
    _commit(wt, f"{STORY}(chore): tmp goes, alpha goes")
    rows = artifact_map.changes(wt, STORY)
    assert "src/tmp.py" not in rows
    assert rows[ALPHA][0] == 0 and rows[ALPHA][1] > 0


def test_created_again_keeps_its_row_deleted_again_vanishes(wt: Path) -> None:
    _write(wt / "src/tmp.py", "t\n")
    _commit(wt, f"{STORY}(feat): tmp")
    (wt / "src/tmp.py").unlink()
    _commit(wt, f"{STORY}(chore): tmp goes")
    _write(wt / "src/tmp.py", "t\nu\n")
    _commit(wt, f"{STORY}(feat): tmp is back")
    # at the tip: the story's work, the lines summed over all three commits
    assert artifact_map.changes(wt, STORY)["src/tmp.py"] == (3, 1)
    (wt / "src/tmp.py").unlink()
    _commit(wt, f"{STORY}(chore): tmp goes again")
    assert "src/tmp.py" not in artifact_map.changes(wt, STORY)


def test_created_again_by_a_rename_round_trip_keeps_its_row(wt: Path) -> None:
    _write(wt / "src/gen.py", "g\n")
    _commit(wt, f"{STORY}(feat): gen")
    (wt / "src/gen.py").rename(wt / "src/mid.py")
    _commit(wt, f"{STORY}(refactor): gen is mid")
    (wt / "src/mid.py").rename(wt / "src/gen.py")
    _commit(wt, f"{STORY}(refactor): mid is gen again")
    rows = artifact_map.changes(wt, STORY)
    assert rows["src/gen.py"] == (2, 1)
    assert "src/mid.py" not in rows


@pytest.mark.skipif(sys.platform != "linux", reason="only Linux holds a name that is not UTF-8")
def test_a_name_that_is_not_utf8_lands_escaped(wt: Path) -> None:
    (wt / "src").mkdir()
    with open(bytes(wt / "src") + b"/bad\xff.py", "w", encoding="utf-8") as handle:
        handle.write("b\n")
    _commit(wt, f"{STORY}(feat): a name that is not UTF-8")
    assert artifact_map.changes(wt, STORY)["src/bad\\xff.py"] == (1, 0)


def test_a_rename_is_a_deletion_and_a_creation(wt: Path) -> None:
    _git(wt, "mv", ALPHA, "_grid4d/ontology/ontology-renamed-blueprint.md")
    _commit(wt, f"{STORY}(refactor): alpha renamed")
    rows = artifact_map.changes(wt, STORY)
    lines = rows[ALPHA][1]
    assert lines > 0 and rows[ALPHA] == (0, lines)
    assert rows["_grid4d/ontology/ontology-renamed-blueprint.md"] == (lines, 0)


def test_a_binary_file_says_so_and_a_quoted_name_lands_verbatim(wt: Path) -> None:
    (wt / "src").mkdir()
    (wt / "src/logo.bin").write_bytes(b"\x00\x01\x02\xff")
    _write(wt / "src/žluťoučký kůň.py", "k\n")
    _commit(wt, f"{STORY}(feat): a logo, a horse")
    text = artifact_map.render(STORY, artifact_map.changes(wt, STORY))
    assert _section(text, "Artifacts") == ["- `src/logo.bin` (binary)",
                                           "- `src/žluťoučký kůň.py` (+1 -0)"]


@pytest.mark.skipif(sys.platform == "win32", reason="a tab in a file name is POSIX-only")
def test_a_path_shaped_like_a_header_is_still_a_path(wt: Path) -> None:
    name = "C" + "a" * 40 + "\tx\ty.txt"
    _write(wt / name, "h\n")
    _commit(wt, f"{STORY}(feat): a hostile name")
    (wt / name).unlink()
    _commit(wt, f"{STORY}(chore): the hostile name goes")
    assert name not in artifact_map.changes(wt, STORY)


# -- R3: the completion -------------------------------------------------------

def test_complete_writes_the_map_into_the_mark_commit(wt: Path, repo: Path) -> None:  # noqa: F811
    _write(wt / "src/tool.py", "t\n")
    _commit(wt, f"{STORY}(feat): the tool")
    story.complete(load(repo), STORY)
    target = repo / f"_grid4d/story/{STORY}-artifact-map.md"
    text = target.read_text(encoding="utf-8")
    assert _section(text, "Artifacts") == ["- `src/tool.py` (+1 -0)"]
    shown = subprocess.run(["git", "show", "--name-only", "--format=%s", "HEAD^2"], cwd=repo,
                           capture_output=True, text=True, encoding="utf-8").stdout
    assert shown.startswith(artifact_map.mark_subject(STORY))
    assert f"_grid4d/story/{STORY}-artifact-map.md" in shown.splitlines()


def test_a_rerun_over_the_same_commits_writes_nothing(wt: Path) -> None:
    _write(wt / "src/tool.py", "t\n")
    _commit(wt, f"{STORY}(feat): the tool")
    target = wt / f"_grid4d/story/{STORY}-artifact-map.md"
    assert artifact_map.write(wt, STORY, target)
    before = target.read_bytes()
    # the completion's own mark commit is not the story's work
    alpha = wt / ALPHA
    alpha.write_text(alpha.read_text(encoding="utf-8") + "\n**Status:** x\n", encoding="utf-8")
    _commit(wt, artifact_map.mark_subject(STORY))
    assert not artifact_map.write(wt, STORY, target)
    assert target.read_bytes() == before and b"\r\n" not in before


# -- the mutants ----------------------------------------------------------------

_POSIX = pytest.mark.skipif(sys.platform == "win32", reason="a tab in a file name is POSIX-only")

ARTIFACT_MUTANTS = [
    ("foreign_commits_taken", "artifact_map.py",
     "        return bool(pattern.match(self.subject)) and", "        return True and",
     "story_commits_and_nothing_else"),
    ("merge_taken", "artifact_map.py",
     '"--diff-merges=off",', '"--diff-merges=first-parent",', "merge_adds_nothing"),
    ("mark_commit_taken", "artifact_map.py",
     " and self.subject != mark\n", "\n", "rerun_over_the_same"),
    ("lines_not_summed", "artifact_map.py",
     "(before[0] + int(added), before[1] + int(deleted))", "(int(added), int(deleted))",
     "story_commits_and_nothing_else"),
    ("binary_counted", "artifact_map.py",
     '            if added == "-" or before[0] is None:\n',
     "            if before[0] is None:\n", "binary_file"),
    ("created_then_deleted_kept", "artifact_map.py",
     "        counts.pop(path, None)\n", "        pass\n", "created_then_deleted"),
    ("created_again_dropped", "artifact_map.py",
     "                gone.discard(path)\n", "", "created_again"),
    pytest.param(("undecodable_name_crashes", "artifact_map.py",
                  ', errors="backslashreplace")', ")", "not_utf8"),
                 marks=pytest.mark.skipif(sys.platform != "linux",
                                          reason="only Linux holds a name that is not UTF-8"),
                 id="undecodable_name_crashes"),
    ("every_deletion_dropped", "artifact_map.py",
     '            elif status == "D" and path in created:\n', '            elif status == "D":\n',
     "created_then_deleted"),
    ("knowledge_not_split", "artifact_map.py",
     '    artifacts = [p for p in paths if not p.endswith(".md")]\n',
     "    artifacts = list(paths)\n", "story_commits_and_nothing_else"),
    ("own_map_listed", "artifact_map.py",
     "    paths = sorted(p for p in rows if Path(p).name != own)\n",
     "    paths = sorted(rows)\n", "own_map_is_never"),
    ("nul_separation_dropped", "artifact_map.py",
     '"--diff-merges=off", "-z",', '"--diff-merges=off",', "quoted_name"),
    pytest.param(("path_tested_as_header", "artifact_map.py",
                  "            expect_path = not expect_path\n", "            pass\n",
                  "shaped_like_a_header"), marks=_POSIX, id="path_tested_as_header"),
    ("rerun_rewrites", "artifact_map.py",
     '    if target.is_file() and target.read_text(encoding="utf-8") == text:\n',
     "    if False:\n", "rerun_over_the_same"),
    ("complete_without_the_map", "story.py",
     '                artifact_map.write(worktree, story, story_dir / f"{story}-artifact-map.md")\n',
     "", "into_the_mark_commit"),
]


@pytest.mark.parametrize("mutant", ARTIFACT_MUTANTS,
                         ids=[m[0] if isinstance(m, tuple) else None for m in ARTIFACT_MUTANTS])
def test_artifact_mutant_is_killed(tmp_path: Path, mutant) -> None:
    _, module, span, replacement, selection = mutant
    src = _copy(tmp_path)
    selection = f"({selection}) and not mutant"
    green = _child(src, selection, SUITE)
    assert green.returncode == 0, f"positive control red:\n{green.stdout[-2000:]}"
    target = src / "ahabase" / module
    text = target.read_text(encoding="utf-8")
    assert text.count(span) == 1, f"mutant span occurs {text.count(span)} times: {span!r}"
    target.write_text(text.replace(span, replacement), encoding="utf-8")
    red = _child(src, selection, SUITE)
    assert red.returncode == 1, f"mutant survived (rc {red.returncode}):\n{red.stdout[-2000:]}"

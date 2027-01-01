"""The completion gate and the archive rehearsal (AHA-0041 R4, R5).

``complete`` runs the story's tests rows through the engine and rehearses
the archive on an export of the tip - both before any write. A refusal
is asserted against every write complete performs: the status mark, the
tag, the merge commit, the archive commit, the worktree removal and the
branch deletion (one snapshot of all six, compared whole). The green
fixtures complete. The mutants run on a copy of the package source in a
child interpreter (the R1 harness), each turning a named test red.

Capability: story-lifecycle
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from ahabase import containment, story
from ahabase.epic import load

from test_grid4d import IDENTITY, _write
from test_story import _branches, _git, _tags, repo  # noqa: F401 - the scratch-Epic fixture
from test_story_tests_mutants import _child, _copy

SUITE = Path(__file__)

TESTS = """# {story}-tests

## Design

The gate fixture.

## Definition

```yaml
tests:
{rows}
```

## Execution

| Test | Result | Date |
|------|--------|------|

## Related

- {story} - the parent story
"""

GREEN = """  - name: R1_green
    description: passes, and leaves a trace outside the tree
    command: echo ran >> {workspace}/gate-ran.log
    expect:
      exit_code: 0"""
RED = """  - name: R2_red
    description: fails
    command: exit 3
    expect:
      exit_code: 0"""


def _rows(worktree: Path, name: str, rows: str) -> None:
    """Replace the story's tests file and commit it."""
    path = worktree / "_grid4d" / "story" / f"{name}-tests.md"
    path.write_text(TESTS.format(story=name, rows=rows), encoding="utf-8")
    _git(worktree, "add", "-A")
    _git(worktree, "commit", "-q", "-m", f"{name}(test): the gate fixture rows")


def _window_one(repo: Path) -> None:
    _write(repo / "_grid4d/story/DEMO.md",
           IDENTITY.replace("**StoryPrefix:** DEMO-\n",
                            "**StoryPrefix:** DEMO-\n**StoryHistoryKeep:** 1\n"))
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "chore: declare the window")


def _git_out(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8").stdout


def _snapshot(repo: Path, name: str) -> dict:
    """Every write complete performs, read at once."""
    worktree = repo.parent / "_worktrees" / repo.name / name
    story_dir = repo / "_grid4d" / "story"
    return {
        # the status mark (the worktree's document and its commit)
        "mark": (worktree / "_grid4d/story" / f"{name}.md").read_text(encoding="utf-8")
        if worktree.is_dir() else None,
        "worktree_head": _git_out(worktree, "rev-parse", "HEAD") if worktree.is_dir() else None,
        "tests_file": (worktree / "_grid4d/story" / f"{name}-tests.md").read_bytes()
        if worktree.is_dir() else None,
        # the tag
        "tags": _tags(repo),
        # the merge commit and the archive commit (the root's history)
        "root_head": _git_out(repo, "rev-parse", "HEAD"),
        "root_log": _git_out(repo, "log", "--format=%s"),
        "story_dir": sorted(p.name for p in story_dir.iterdir()),
        "history": sorted(p.name for p in (story_dir / "history").iterdir()),
        # the worktree removal and the branch deletion
        "worktree": worktree.is_dir(),
        "branches": _branches(repo),
        "porcelain": _git_out(repo, "status", "--porcelain"),
    }


def _completed_one(repo: Path) -> None:
    """Window 1 and DEMO-0002 completed green: the next completion would
    archive DEMO-0002 (the archive commit exists to be refused)."""
    _window_one(repo)
    story.complete(load(repo), story.create(load(repo), "first story").name)
    assert (repo / "_grid4d/story/DEMO-0002.md").is_file()


# --- R4: the completion gate ---------------------------------------------------

def test_r4_a_red_row_refuses_with_nothing_written(repo: Path, tmp_path: Path) -> None:
    """A red row refuses by name; none of the six writes happened, the
    tests file is restored byte for byte, the green row did run."""
    _completed_one(repo)
    worktree = story.create(load(repo), "second story")
    _rows(worktree, "DEMO-0003", GREEN + "\n" + RED)
    before = _snapshot(repo, "DEMO-0003")
    with pytest.raises(story.StoryError, match="completion gate refuses DEMO-0003: R2_red"):
        story.complete(load(repo), "DEMO-0003")
    assert _snapshot(repo, "DEMO-0003") == before
    assert "**Status:** in_progress" in before["mark"]
    assert "vDEMO-0003" not in before["tags"]
    assert "DEMO-0002.md" in before["story_dir"]  # the archive would have moved it
    assert (tmp_path / "gate-ran.log").read_text(encoding="utf-8").count("ran") == 1  # the rows ran


def test_r4_the_green_fixture_completes_and_the_gate_records_nothing(repo: Path,
                                                                 tmp_path: Path) -> None:
    """Green rows complete; the gate ran them; the merged tests file is the
    committed one (the gate is a check, the table stays the author's)."""
    worktree = story.create(load(repo), "first story")
    _rows(worktree, "DEMO-0002", GREEN)
    committed = (worktree / "_grid4d/story/DEMO-0002-tests.md").read_bytes()
    story.complete(load(repo), "DEMO-0002")
    assert _tags(repo) == ["vDEMO-0002"]
    assert (tmp_path / "gate-ran.log").read_text(encoding="utf-8").count("ran") == 1
    assert (repo / "_grid4d/story/DEMO-0002-tests.md").read_bytes() == committed


def test_r4_the_unfilled_template_row_refuses(repo: Path) -> None:
    """The package's default template mints R1_placeholder: an untouched
    story cannot complete."""
    (repo / "_grid4d/pattern/demo-tests.md").unlink()
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "chore: back to the package default")
    story.create(load(repo), "first story")
    before = _snapshot(repo, "DEMO-0002")
    with pytest.raises(story.StoryError, match="refuses DEMO-0002: R1_placeholder"):
        story.complete(load(repo), "DEMO-0002")
    assert _snapshot(repo, "DEMO-0002") == before


def test_r4_a_definition_that_cannot_run_refuses(repo: Path) -> None:
    worktree = story.create(load(repo), "first story")
    (worktree / "_grid4d/story/DEMO-0002-tests.md").write_text(
        "# DEMO-0002-tests\n\n## Design\n\nnone\n\n## Definition\n\nno yaml\n\n"
        "## Execution\n\n## Related\n", encoding="utf-8")
    _git(worktree, "add", "-A")
    _git(worktree, "commit", "-q", "-m", "DEMO-0002(test): no rows")
    before = _snapshot(repo, "DEMO-0002")
    with pytest.raises(story.StoryError, match="the definition does not run"):
        story.complete(load(repo), "DEMO-0002")
    assert _snapshot(repo, "DEMO-0002") == before


def test_r4_rows_that_dirty_the_worktree_refuse(repo: Path) -> None:
    worktree = story.create(load(repo), "first story")
    _rows(worktree, "DEMO-0002", """  - name: R1_stray
    description: green, but leaves a file in the tree
    command: touch stray.txt
    expect:
      exit_code: 0""")
    before = _snapshot(repo, "DEMO-0002")
    with pytest.raises(story.StoryError, match="left the worktree dirty.*stray.txt"):
        story.complete(load(repo), "DEMO-0002")
    assert _snapshot(repo, "DEMO-0002") == before


def test_r4_rows_that_move_the_head_refuse(repo: Path) -> None:
    """A row that commits leaves a clean tree; the tag would then name a
    commit the rehearsal never saw (review home-6455)."""
    worktree = story.create(load(repo), "first story")
    _rows(worktree, "DEMO-0002", """  - name: R1_commits
    description: green, but commits in the worktree
    command: git commit -q --allow-empty -m 'ROW COMMIT'
    expect:
      exit_code: 0""")
    before = _snapshot(repo, "DEMO-0002")
    with pytest.raises(story.StoryError, match="the rows moved the worktree's head"):
        story.complete(load(repo), "DEMO-0002")
    after = _snapshot(repo, "DEMO-0002")
    assert after.pop("worktree_head") != before.pop("worktree_head")
    assert after == before
    assert "ROW COMMIT" not in _git_out(repo, "log", "--format=%s", "main")


# --- R5: the archive rehearsal -------------------------------------------------

POINTER = """# Demo Pointer

> An idea that points at a story document by its path.

See [the first story](../story/DEMO-0002.md).
"""


def _pre_0040_links(monkeypatch: pytest.MonkeyPatch) -> None:
    """The link checker without AHA-0040's history fallback: a path into a
    story folder resolves only where it points. The checker in force
    resolves such a path in ``history/`` too, so a real archive leaves no
    unresolved link today; this stands in for any link class a future
    archive could break - the rehearsal must catch whatever the checker
    reports, the archive being the cause."""
    original = containment._resolves

    def resolves(target, path, targets, root):
        resolved = (path.parent / target).resolve()
        if "/" in target and resolved.parent.name == "story":
            return any(c.is_file() for c in (resolved, resolved.parent / (resolved.name + ".md")))
        return original(target, path, targets, root)

    monkeypatch.setattr(containment, "_resolves", resolves)


def test_r5_an_archive_that_breaks_a_link_refuses(repo: Path, tmp_path: Path,
                                              monkeypatch: pytest.MonkeyPatch) -> None:
    """The tip holds (DEMO-0002 is in story/); the completion would archive
    DEMO-0002 and leave the idea's link unresolved: refused by the
    rehearsal with the finding named, nothing written, no row run."""
    _pre_0040_links(monkeypatch)
    _completed_one(repo)
    worktree = story.create(load(repo), "second story")
    _rows(worktree, "DEMO-0003", GREEN)
    _write(worktree / "_grid4d/idea/idea-pointer.md", POINTER)
    _git(worktree, "add", "-A")
    _git(worktree, "commit", "-q", "-m", "DEMO-0003(docs): the pointer")
    assert story._findings(load(worktree)) == story._findings(load(repo))  # the tip adds none
    (tmp_path / "gate-ran.log").unlink(missing_ok=True)
    before = _snapshot(repo, "DEMO-0003")
    with pytest.raises(story.StoryError, match="(?s)archive rehearsal of DEMO-0003.*"
                                               "unresolved-link: _grid4d/idea/idea-pointer.md"):
        story.complete(load(repo), "DEMO-0003")
    assert _snapshot(repo, "DEMO-0003") == before
    assert not (tmp_path / "gate-ran.log").exists()  # the rehearsal precedes the rows


OPEN_ASK = """
### Decisions

**D-1 - which way** (the gate fixture, 2026-12-30)

- **Situation:** two ways
  | Way | Cost |
  |-----|------|
  | A | low |
- **Question:** which way?
- **Options:**
  - **A - left** - enables: speed; excludes: depth; obliges: nothing
  - **B - right** - enables: depth; excludes: speed; obliges: a review
- **Precedent:** none
"""


def test_r5_an_open_ask_refuses_once_the_marking_completes_the_story(repo: Path) -> None:
    """A real finding the completion introduces: an unanswered ask to the
    Human is a finding only on a completed story - the tip holds, the
    rehearsed (marked) tree does not; refused, nothing written."""
    worktree = story.create(load(repo), "first story")
    doc = worktree / "_grid4d/story/DEMO-0002.md"
    text = doc.read_text(encoding="utf-8")
    doc.write_text(text.replace("## Notes\n", "## Notes\n" + OPEN_ASK, 1), encoding="utf-8")
    _git(worktree, "add", "-A")
    _git(worktree, "commit", "-q", "-m", "DEMO-0002(docs): an open ask")
    assert not [f for f in story._findings(load(worktree)) if f.startswith("decision")]
    before = _snapshot(repo, "DEMO-0002")
    with pytest.raises(story.StoryError, match="(?s)archive rehearsal of DEMO-0002.*decision: "
                                               "_grid4d/story/DEMO-0002.md - D-1"):
        story.complete(load(repo), "DEMO-0002")
    assert _snapshot(repo, "DEMO-0002") == before


def test_r5_a_finding_the_tip_already_carries_refuses(repo: Path) -> None:
    """The rule holds for the whole tree, not only for the increment: the
    tip drops the capability vocabulary, verify reports it at the tip
    already, and the completion is refused all the same, nothing written."""
    worktree = story.create(load(repo), "first story")
    (worktree / "_grid4d/ontology/ontology-capabilities-index.md").unlink()
    _git(worktree, "add", "-A")
    _git(worktree, "commit", "-q", "-m", "DEMO-0002(docs): drop the vocabulary")
    assert any(line.startswith("CAPABILITY index missing") for line in
               story._findings(load(worktree)))
    before = _snapshot(repo, "DEMO-0002")
    with pytest.raises(story.StoryError, match="(?s)archive rehearsal of DEMO-0002.*"
                                               "CAPABILITY index missing"):
        story.complete(load(repo), "DEMO-0002")
    assert _snapshot(repo, "DEMO-0002") == before


def test_r5_a_link_the_story_itself_breaks_refuses(repo: Path) -> None:
    """The story's own commit breaks a link (no archive involved): the tip
    carries the finding, and the completion refuses it."""
    worktree = story.create(load(repo), "first story")
    _write(worktree / "_grid4d/idea/idea-dangling.md",
           "# Dangling\n\n## Overview\n\nSee [gone](story/DEMO-9999.md).\n")
    _git(worktree, "add", "-A")
    _git(worktree, "commit", "-q", "-m", "DEMO-0002(docs): a dangling pointer")
    before = _snapshot(repo, "DEMO-0002")
    with pytest.raises(story.StoryError, match="(?s)archive rehearsal of DEMO-0002.*"
                                               "idea-dangling.md"):
        story.complete(load(repo), "DEMO-0002")
    assert _snapshot(repo, "DEMO-0002") == before


def test_r5_the_clean_tree_completes(repo: Path) -> None:
    """The positive control: the scratch Epic verifies clean, so its first
    story completes through the rehearsal."""
    worktree = story.create(load(repo), "first story")
    assert story._findings(load(worktree)) == []
    story.complete(load(repo), "DEMO-0002")
    assert _tags(repo) == ["vDEMO-0002"]


def test_r5_the_rehearsal_and_the_completion_share_one_marking_and_one_window(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Each shared function is called twice - once on the export, once on
    the real tree - so a real path that marks or archives by its own code
    shows one call."""
    calls: dict[str, list[str]] = {"mark": [], "window": []}
    mark, window = story._mark_completed, story._archive_window

    def spy_mark(text: str) -> str:
        calls["mark"].append(text.split("\n", 1)[0])
        return mark(text)

    def spy_window(epic) -> None:
        calls["window"].append(str(epic.root))
        window(epic)

    monkeypatch.setattr(story, "_mark_completed", spy_mark)
    monkeypatch.setattr(story, "_archive_window", spy_window)
    story.complete(load(repo), story.create(load(repo), "first story").name)
    assert calls["mark"] == ["# DEMO-0002: first story"] * 2
    assert len(calls["window"]) == 2 and calls["window"][1] == str(repo.resolve())
    assert calls["window"][0] != calls["window"][1]  # the first is the export


# --- the mutants ---------------------------------------------------------------

REFUSAL = "test_r4_a_red_row_refuses_with_nothing_written"
REHEARSAL = "test_r5_an_archive_that_breaks_a_link_refuses"
SHARED = "test_r5_the_rehearsal_and_the_completion_share_one_marking_and_one_window"
GATE_CALL = "        _gate(worktree, story)\n"
MERGE_END = "\n        _archive_window(epic)\n"

# the delta rule (findings after the marking minus those at the tip) put back
DOC_LINE = '        doc = export / "_grid4d" / "story" / f"{story}.md"\n'
DELTA = [(DOC_LINE, "        before = set(_findings(load(export)))\n" + DOC_LINE),
         ("        return _findings(load(export))\n",
          "        return [x for x in _findings(load(export)) if x not in before]\n")]

# (id, [(span, replacement), ...], -k selection) - each span occurs once in story.py
STORY_MUTANTS = [
    ("r4_gate_skipped", [(GATE_CALL, "")], REFUSAL),
    ("r4_gate_after_the_merge", [(GATE_CALL, ""), (MERGE_END, "\n" + GATE_CALL.rstrip("\n")
                                                + "\n        _archive_window(epic)\n")], REFUSAL),
    ("r4_gate_red_ignored", [("    if code != 0:\n", "    if False:\n")], REFUSAL),
    ("r4_gate_tests_file_not_restored", [("        tests.write_bytes(before)\n", "        pass\n")],
     "test_r4_the_green_fixture_completes"),
    ("r4_gate_dirty_tree_ignored", [("    if left:\n", "    if False:\n")],
     "test_r4_rows_that_dirty_the_worktree_refuse"),
    ("r4_gate_head_moved_ignored", [("    if moved != head:\n", "    if False:\n")],
     "test_r4_rows_that_move_the_head_refuse"),
    ("r5_rehearsal_skipped", [("findings = _rehearse(worktree, story)", "findings = []")], REHEARSAL),
    ("r5_rehearsal_window_skipped", [("        _archive_window(load(export))\n", "")], REHEARSAL),
    ("r5_archive_window_no_op", [("    if not beyond:\n        return\n", "    return\n")], REHEARSAL),
    ("r5_rehearsal_marking_skipped_open_ask",
     [('        doc.write_text(_mark_completed(doc.read_text(encoding="utf-8")), '
       'encoding="utf-8")\n        _archive_window(load(export))', "        _archive_window(load(export))")],
     "test_r5_an_open_ask_refuses"),
    ("r5_rehearsal_marking_skipped",
     [('        doc.write_text(_mark_completed(doc.read_text(encoding="utf-8")), '
       'encoding="utf-8")\n        _archive_window(load(export))', "        _archive_window(load(export))")],
     REHEARSAL),
    ("r5_rehearsal_delta_not_absolute", DELTA,
     "test_r5_a_finding_the_tip_already_carries_refuses"),
    ("r5_rehearsal_delta_misses_the_storys_own_break", DELTA,
     "test_r5_a_link_the_story_itself_breaks_refuses"),
    ("r5_real_marking_diverges",
     [("                    doc.write_text(_mark_completed(doc.read_text(encoding=\"utf-8\")),\n"
       "                                   encoding=\"utf-8\")\n",
       "                    doc.write_text(re.sub(r\"^(\\*\\*Status:\\*\\*).*$\", r\"\\1 completed\", "
       "doc.read_text(encoding=\"utf-8\"), count=1, flags=re.MULTILINE), encoding=\"utf-8\")\n")],
     SHARED),
]


@pytest.mark.skipif(sys.platform == "win32", reason="the gate rows run POSIX shells")
@pytest.mark.parametrize("mutant", STORY_MUTANTS, ids=[m[0] for m in STORY_MUTANTS])
def test_story_mutant_is_killed(tmp_path: Path, mutant) -> None:
    _, edits, selection = mutant
    src = _copy(tmp_path)
    green = _child(src, selection, SUITE)
    assert green.returncode == 0, f"positive control red:\n{green.stdout[-2000:]}"
    target = src / "ahabase" / "story.py"
    text = target.read_text(encoding="utf-8")
    for span, replacement in edits:
        assert text.count(span) == 1, f"mutant span occurs {text.count(span)} times: {span!r}"
        text = text.replace(span, replacement)
    target.write_text(text, encoding="utf-8")
    red = _child(src, selection, SUITE)
    assert red.returncode == 1, f"mutant survived (rc {red.returncode}):\n{red.stdout[-2000:]}"

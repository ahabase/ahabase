"""A story's knowledge map written by the base (AHA-0047).

The row writer (R1): the action sections, the action ranking, the
template's placeholder. The hook door (R2, R3): a tool event of the
story's own tree recorded - Read, Write, Edit and a shell command's
documents - and every document that must not enter refused by name:
another repository's, one the story tree does not hold, the story's own
record, a non-document; a completed story's map frozen; ``ahabase story
record`` exits 0 whatever it is fed. The completion (R4): the Created and
Updated rows derived from the story's commits land in the mark commit.
Each guard is pinned by a mutant.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import pytest
from click.testing import CliRunner

from ahabase import knowledge_map, story
from ahabase.cli_story import story_group
from ahabase.epic import load

from test_grid4d import _write
from test_story import _git, repo  # noqa: F401 - the scratch-Epic fixture
from test_story_tests_mutants import _child, _copy

SUITE = Path(__file__)
STORY = "DEMO-0002"
ALPHA = "_grid4d/ontology/ontology-alpha-blueprint.md"
TEMPLATE = """# DEMO-0002 Knowledge Map

> Knowledge consumed, updated, and created during the story.

**Story:** [DEMO-0002](DEMO-0002)

## Consumed

- {DOC} - why it was consumed

## Updated

- {DOC} - what changed in it

## Created

- {DOC} - why it was created
"""


def _rows(text: str, action: str) -> list[str]:
    lines = text.splitlines()
    start = lines.index(f"## {action}")
    rows = []
    for line in lines[start + 1:]:
        if line.startswith("## "):
            break
        if line.strip():
            rows.append(line)
    return rows


@pytest.fixture
def km(tmp_path: Path) -> Path:
    path = tmp_path / "DEMO-0002-knowledge-map.md"
    path.write_text(TEMPLATE, encoding="utf-8")
    return path


# -- R1: the row writer -------------------------------------------------------

def test_a_row_lands_in_its_section_and_the_placeholder_leaves(km: Path) -> None:
    assert knowledge_map.record(km, "ontology-alpha-blueprint", "Consumed", "Rule")
    text = km.read_text(encoding="utf-8")
    assert _rows(text, "Consumed") == ["- [ontology-alpha-blueprint](ontology-alpha-blueprint) (Rule)"]
    assert _rows(text, "Updated") == ["- {DOC} - what changed in it"]
    assert text.startswith(TEMPLATE.split("## Consumed")[0])
    assert "\n\n## Updated\n" in text


def test_a_stronger_action_moves_the_row_a_weaker_one_is_a_duplicate(km: Path) -> None:
    assert knowledge_map.record(km, "doc-a", "Consumed", "Entry")
    assert not knowledge_map.record(km, "doc-a", "Consumed", "Entry")
    assert knowledge_map.record(km, "doc-a", "Updated", "Entry")
    text = km.read_text(encoding="utf-8")
    assert _rows(text, "Consumed") == []
    assert _rows(text, "Updated") == ["- [doc-a](doc-a) (Entry)"]
    assert not knowledge_map.record(km, "doc-a", "Consumed", "Entry")
    assert knowledge_map.record(km, "doc-a", "Created", "Entry")
    assert not knowledge_map.record(km, "doc-a", "Updated", "Entry")
    text = km.read_text(encoding="utf-8")
    assert _rows(text, "Updated") == [] and _rows(text, "Created") == ["- [doc-a](doc-a) (Entry)"]
    assert text.count("[doc-a]") == 1


def test_a_missing_section_is_created_and_a_foreign_action_refused(km: Path) -> None:
    km.write_text("# DEMO-0002 Knowledge Map\n\n## Consumed\n", encoding="utf-8")
    assert knowledge_map.record(km, "doc-b", "Created", "Entry")
    assert _rows(km.read_text(encoding="utf-8"), "Created") == ["- [doc-b](doc-b) (Entry)"]
    with pytest.raises(knowledge_map.MapError, match="no action 'Read'"):
        knowledge_map.record(km, "doc-b", "Read", "Entry")


def test_the_row_kind_follows_the_name_and_the_place() -> None:
    assert knowledge_map.role("ontology-x-blueprint") == "Rule"
    assert knowledge_map.role("x-mapping") == "Rule"
    assert knowledge_map.role("DEMO-0001-tests") == "Check"
    assert knowledge_map.role("x", "_grid4d/_generated/x.md") == "Generated"
    assert knowledge_map.role("issue-x") == "Entry"


# -- R2, R3: the hook door ------------------------------------------------------

@pytest.fixture
def wt(repo: Path) -> Path:  # noqa: F811 - the fixture imported above
    return story.create(load(repo), "map work")


def _event(tool: str, cwd: Path, **tool_input: str) -> dict:
    return {"tool_name": tool, "tool_input": tool_input, "cwd": str(cwd)}


def _map(wt: Path) -> str:
    return (wt / "_grid4d/story/DEMO-0002-knowledge-map.md").read_text(encoding="utf-8")


def test_reads_writes_and_edits_of_the_story_tree_are_recorded(wt: Path) -> None:
    out = knowledge_map.hook(_event("Read", wt, file_path=str(wt / ALPHA)))
    assert out == ["recorded: ontology-alpha-blueprint (Rule) as Consumed in "
                   "DEMO-0002-knowledge-map.md"]
    _write(wt / "_grid4d/ontology/ontology-beta-blueprint.md", "# Beta\n")
    knowledge_map.hook(_event("Write", wt, file_path=str(wt / "_grid4d/ontology/ontology-beta-blueprint.md")))
    # a relative file path resolves against the event's working directory
    knowledge_map.hook(_event("Edit", wt, file_path="_grid4d/story/DEMO-Priorities.md"))
    text = _map(wt)
    assert _rows(text, "Consumed") == ["- [ontology-alpha-blueprint](ontology-alpha-blueprint) (Rule)"]
    assert _rows(text, "Created") == ["- [ontology-beta-blueprint](ontology-beta-blueprint) (Rule)"]
    assert _rows(text, "Updated") == ["- [DEMO-Priorities](DEMO-Priorities) (Entry)"]


def test_a_shell_command_records_its_documents_but_not_a_revision(wt: Path) -> None:
    command = (f"cat {ALPHA} | head; sed -n 1,5p {wt}/_grid4d/story/DEMO-Priorities.md; "
               "git show HEAD:_grid4d/story/DEMO.md; cat missing.md")
    knowledge_map.hook(_event("Bash", wt, command=command))
    rows = _rows(_map(wt), "Consumed")
    assert rows == ["- [ontology-alpha-blueprint](ontology-alpha-blueprint) (Rule)",
                    "- [DEMO-Priorities](DEMO-Priorities) (Entry)"]
    # a leading cd moves the base; a bare name inside a knowledge folder counts
    knowledge_map.hook(_event("Bash", wt, command="cd _grid4d/story && cat DEMO.md"))
    assert "- [DEMO](DEMO) (Entry)" in _rows(_map(wt), "Consumed")


def test_a_windows_spelling_is_one_path_a_revision_none() -> None:
    # a drive letter and either separator: the whole path, never a relative tail
    for spelled in (r"D:\a\ahabase\DEMO-0002/_grid4d/story/DEMO-Priorities.md",
                    r"D:\a\ahabase\DEMO-0002\_grid4d\ontology\x.md",
                    r"_grid4d\ontology\x.md"):
        assert knowledge_map._MD_IN_COMMAND.findall(f"type {spelled}") == [spelled]
        assert knowledge_map._ANY_MD.findall(f"type {spelled}") in ([], [spelled])
    for revision in ("git show HEAD:_grid4d/a.md", "git show HEAD:./_grid4d/a.md"):
        assert knowledge_map._MD_IN_COMMAND.findall(revision) == []
        assert knowledge_map._ANY_MD.findall(revision) == []


def test_another_repositorys_document_never_enters(wt: Path, tmp_path: Path) -> None:
    other = tmp_path / "other"
    _write(other / ALPHA, "# Alpha elsewhere\n")
    _git(other, "init", "-q")
    out = knowledge_map.hook(_event("Read", wt, file_path=str(other / ALPHA)))
    assert out == [f"skipped: {(other / ALPHA).resolve()} belongs to another repository"]
    assert _rows(_map(wt), "Consumed") == ["- {DOC} - why it was consumed"]


def test_the_story_record_and_what_the_tree_lacks_are_skipped(wt: Path, repo: Path) -> None:  # noqa: F811
    _write(repo / "_grid4d/ontology/ontology-late-blueprint.md", "# Late\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "chore: a document after the branch point")
    cases = {
        str(wt / "_grid4d/story/DEMO-0002.md"): "DEMO-0002 is the story's own record",
        str(wt / "_grid4d/story/DEMO-0002-knowledge-map.md"):
            "DEMO-0002-knowledge-map is the story's own record",
        str(repo / "_grid4d/ontology/ontology-late-blueprint.md"):
            "_grid4d/ontology/ontology-late-blueprint.md is not in the story tree",
    }
    for path, reason in cases.items():
        out = knowledge_map.hook(_event("Read", wt, file_path=path))
        assert len(out) == 1 and out[0].startswith("skipped: ") and reason in out[0], out
    _write(wt / "notes.md", "# outside\n")
    assert "is not under _grid4d" in knowledge_map.hook(
        _event("Read", wt, file_path=str(wt / "notes.md")))[0]
    assert knowledge_map.hook(_event("Read", wt, file_path=str(wt / "pyproject.toml"))) == [
        "skipped: pyproject.toml is not a knowledge document"]
    assert knowledge_map.hook(_event("Grep", wt, pattern="x")) == ["Grep: not a document tool"]
    text = _map(wt)
    assert all(_rows(text, a)[0].startswith("- {DOC}") for a in ("Consumed", "Updated", "Created"))


def test_a_main_tree_read_of_a_document_the_story_holds_is_recorded(wt: Path, repo: Path) -> None:  # noqa: F811
    knowledge_map.hook(_event("Read", wt, file_path=str(repo / ALPHA)))
    assert _rows(_map(wt), "Consumed") == ["- [ontology-alpha-blueprint](ontology-alpha-blueprint) (Rule)"]


def test_a_generated_page_is_recorded_as_generated(wt: Path) -> None:
    _write(wt / "_grid4d/_generated/demo-map.md", "# generated\n")
    knowledge_map.hook(_event("Read", wt, file_path=str(wt / "_grid4d/_generated/demo-map.md")))
    assert _rows(_map(wt), "Consumed") == ["- [demo-map](demo-map) (Generated)"]


def test_a_completed_story_and_a_tree_on_no_story_branch_record_nothing(wt: Path, repo: Path) -> None:  # noqa: F811
    doc = wt / "_grid4d/story/DEMO-0002.md"
    doc.write_text(doc.read_text(encoding="utf-8").replace("**Status:** in_progress",
                                                           "**Status:** completed"), encoding="utf-8")
    before = _map(wt)
    with pytest.raises(knowledge_map.MapError, match="DEMO-0002 is completed - its map is frozen"):
        knowledge_map.hook(_event("Read", wt, file_path=str(wt / ALPHA)))
    assert _map(wt) == before
    with pytest.raises(knowledge_map.MapError, match="the branch 'main' names no story of"):
        knowledge_map.hook(_event("Read", repo, file_path=str(repo / ALPHA)))


def test_the_door_records_and_always_exits_zero(wt: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    event = json.dumps(_event("Read", wt, file_path=str(wt / ALPHA)))
    result = runner.invoke(story_group, ["record"], input=event)
    assert result.exit_code == 0
    assert "record: recorded: ontology-alpha-blueprint (Rule) as Consumed" in result.output
    shapes = [{"tool_name": "Read", "cwd": str(wt), "tool_input": "x"},
              {"tool_name": "Read", "cwd": str(wt), "tool_input": [1]},
              {"tool_name": "Read", "cwd": str(wt), "tool_input": {"file_path": 5}},
              {"tool_name": "Read", "cwd": 5, "tool_input": {"file_path": str(wt / ALPHA)}},
              {"tool_name": "Bash", "cwd": str(wt), "tool_input": {"command": ["cat"]}},
              {"tool_name": ["Read"], "cwd": str(wt), "tool_input": {}}]
    feeds = ["not json", "[1, 2]", json.dumps(_event("Read", tmp_path, file_path=str(wt / ALPHA)))]
    for feed in feeds + [json.dumps(shape) for shape in shapes]:
        result = runner.invoke(story_group, ["record"], input=feed)
        assert result.exit_code == 0 and "record: not recorded: " in result.output, result.output


_HOLDER = """
import sys
from pathlib import Path
from ahabase import knowledge_map
with knowledge_map.map_lock(Path(sys.argv[1]), sys.argv[2]):
    print("held", flush=True)
    sys.stdin.read()
"""


def _hold(tree: Path) -> subprocess.Popen:
    """Another process holding the story's map lock until its stdin closes."""
    holder = subprocess.Popen([sys.executable, "-c", _HOLDER, str(tree), STORY],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              text=True, encoding="utf-8")
    assert holder.stdout.readline().strip() == "held"
    return holder


def _release(holder: subprocess.Popen) -> None:
    holder.stdin.close()
    holder.wait(timeout=30)


def test_a_held_map_lock_refuses_the_hook_by_name(wt: Path, monkeypatch) -> None:
    monkeypatch.setattr(knowledge_map, "_LOCK_TIMEOUT", 0.5)
    holder = _hold(wt)
    try:
        started = time.monotonic()
        with pytest.raises(knowledge_map.MapError,
                           match="the knowledge map of DEMO-0002 is locked"):
            knowledge_map.hook(_event("Read", wt, file_path=str(wt / ALPHA)))
        assert time.monotonic() - started >= 0.5
        assert "ontology-alpha-blueprint" not in _map(wt)
    finally:
        _release(holder)
    knowledge_map.hook(_event("Read", wt, file_path=str(wt / ALPHA)))
    assert "- [ontology-alpha-blueprint](ontology-alpha-blueprint) (Rule)" in _rows(_map(wt), "Consumed")


# -- R4: the completion derives Created and Updated from git --------------------

def test_a_held_map_lock_refuses_complete_before_any_write(wt: Path, repo: Path,  # noqa: F811
                                                           monkeypatch) -> None:
    monkeypatch.setattr(knowledge_map, "_LOCK_TIMEOUT", 0.5)
    head = story._git(repo, "rev-parse", "HEAD")
    holder = _hold(wt)
    try:
        with pytest.raises(story.StoryError,
                           match="DEMO-0002 is locked .* - re-run complete DEMO-0002"):
            story.complete(load(repo), STORY)
    finally:
        _release(holder)
    # the tree as it was: the named re-run reaches and completes
    assert story._git(wt, "status", "--porcelain") == ""
    assert "**Status:** in_progress" in (wt / "_grid4d/story/DEMO-0002.md").read_text(encoding="utf-8")
    assert story._git(repo, "rev-parse", "HEAD") == head
    story.complete(load(repo), STORY)
    assert "**Status:** completed" in (repo / "_grid4d/story/DEMO-0002.md").read_text(encoding="utf-8")


def test_complete_writes_the_rows_git_shows(wt: Path, repo: Path) -> None:  # noqa: F811
    # written by plain file operations - no hook saw them
    _write(wt / "_grid4d/ontology/ontology-beta-blueprint.md", "# Beta\n\n**State:** planned\n")
    _write(wt / "_grid4d/ontology/ontology-gone-blueprint.md", "# Gone\n")
    alpha = wt / ALPHA
    alpha.write_text(alpha.read_text(encoding="utf-8") + "\nMore.\n", encoding="utf-8")
    _git(wt, "add", "-A")
    _git(wt, "commit", "-q", "-m", f"{STORY}(feat): beta, alpha grows")
    (wt / "_grid4d/ontology/ontology-gone-blueprint.md").unlink()
    _write(wt / "_grid4d/ontology/00-demo-ontology-index.md",
           "# demo Ontology\n\n## Vocabulary\n\n- [Alpha](ontology-alpha-blueprint)\n"
           "- [Beta](ontology-beta-blueprint)\n")
    _git(wt, "add", "-A")
    # a commit that names no story is not the story's
    _git(wt, "commit", "-q", "-m", "chore: the index names beta, gone goes")
    assert knowledge_map.change_set(wt, STORY) == {
        "created": ["_grid4d/ontology/ontology-beta-blueprint.md",
                    "_grid4d/ontology/ontology-gone-blueprint.md",
                    "_grid4d/story/DEMO-0002-tests.md"],
        "updated": [ALPHA]}
    story.complete(load(repo), STORY)
    text = (repo / "_grid4d/story/DEMO-0002-knowledge-map.md").read_text(encoding="utf-8")
    # gone: created by the story, removed by a later commit - no row that would not resolve
    assert _rows(text, "Created") == ["- [ontology-beta-blueprint](ontology-beta-blueprint) (Rule)",
                                      "- [DEMO-0002-tests](DEMO-0002-tests) (Check)"]
    assert "- [ontology-alpha-blueprint](ontology-alpha-blueprint) (Rule)" in _rows(text, "Updated")
    assert "00-demo-ontology-index" not in text
    shown = subprocess.run(["git", "show", "--stat", "--format=%s", "HEAD^2"], cwd=repo,
                           capture_output=True, text=True, encoding="utf-8").stdout
    assert shown.startswith(f"{STORY}(chore): mark completed") and "knowledge-map" in shown


def test_the_net_state_folds_adds_deletes_and_renames(wt: Path) -> None:
    _write(wt / "_grid4d/ontology/ontology-tmp-blueprint.md", "# Tmp\n")
    _git(wt, "add", "-A")
    _git(wt, "commit", "-q", "-m", f"{STORY}(feat): tmp")
    (wt / "_grid4d/ontology/ontology-tmp-blueprint.md").unlink()
    _git(wt, "mv", "_grid4d/story/DEMO-Priorities.md", "_grid4d/story/DEMO-Priorities-moved.md")
    _git(wt, "add", "-A")
    _git(wt, "commit", "-q", "-m", f"docs({STORY}): tmp goes, a pure rename")
    minted = {"created": ["_grid4d/story/DEMO-0002-tests.md"], "updated": []}
    assert knowledge_map.change_set(wt, STORY) == minted
    (wt / "_grid4d/_archive").mkdir()
    _git(wt, "mv", ALPHA, "_grid4d/_archive/ontology-alpha-blueprint.md")
    _git(wt, "commit", "-q", "-m", f"{STORY}(chore): alpha archived")
    assert knowledge_map.change_set(wt, STORY) == minted
    _git(wt, "mv", "_grid4d/_archive/ontology-alpha-blueprint.md", ALPHA)
    _git(wt, "commit", "-q", "-m", f"{STORY}(chore): alpha back")
    assert knowledge_map.change_set(wt, STORY) == {
        "created": [ALPHA, "_grid4d/story/DEMO-0002-tests.md"], "updated": []}


def test_a_story_id_ends_at_a_word_boundary() -> None:
    pattern = knowledge_map._subject_pattern("DEMO-0002")
    for subject in ("DEMO-0002(feat): x", "feat(DEMO-0002): x", "wiki: DEMO-0002 x", "DEMO-0002 docs: x"):
        assert pattern.match(subject), subject
    for subject in ("DEMO-00021(feat): x", "wiki: DEMO-00021 x", "chore: DEMO-0002", "merge DEMO-0002"):
        assert not pattern.match(subject), subject


# -- the mutants ----------------------------------------------------------------

MAP_MUTANTS = [
    ("rank_ignored", "knowledge_map.py",
     "        if RANK[action] <= RANK[held]:\n", "        if False:\n", "stronger_action_moves"),
    ("placeholder_kept", "knowledge_map.py",
     "    body = [line for line in lines[start + 1:end] if not PLACEHOLDER_RE.match(line)]\n",
     "    body = list(lines[start + 1:end])\n", "placeholder_leaves"),
    ("foreign_repository_recorded", "knowledge_map.py",
     "    if _common_dir(path.parent) != _common_dir(tree):\n", "    if False:\n",
     "another_repositorys_document"),
    ("absent_in_tree_recorded", "knowledge_map.py",
     '    if kind != "Generated" and not (tree / rel).is_file():\n', "    if False:\n",
     "what_the_tree_lacks"),
    ("story_record_recorded", "knowledge_map.py",
     "    if name == story or STORY_MAP_RE.fullmatch(name):\n", "    if False:\n",
     "what_the_tree_lacks"),
    ("revision_spelling_recorded", "knowledge_map.py",
     """    r"(?<![:\\w/\\\\.-])((?:(?:""", """    r"(?<![\\w/\\\\.-])((?:(?:""",
     "not_a_revision or a_revision_none"),
    ("windows_drive_dropped", "knowledge_map.py",
     """((?:(?:[A-Za-z]:)?[^""", """((?:(?:)?[^""", "windows_spelling"),
    ("backslash_separator_dropped", "knowledge_map.py",
     """    r"_grid4d[/\\\\][^""", """    r"_grid4d/[^""", "windows_spelling"),
    ("completed_not_frozen", "knowledge_map.py",
     "    if doc.is_file() and re.search(", "    if False and re.search(", "completed_story"),
    ("door_exits_red", "cli_story.py",
     '        lines = [f"not recorded: {error}"]\n',
     '        click.echo(f"record: not recorded: {error}", err=True)\n        sys.exit(1)\n',
     "always_exits_zero"),
    ("event_shape_unchecked", "knowledge_map.py",
     '    if not isinstance(tool_input, dict):\n', "    if False:\n", "always_exits_zero"),
    ("lock_removed", "knowledge_map.py",
     '        with _platform.lock(_common_dir(tree) / f"ahabase-km-{story}.lock",\n'
     "                            timeout=_LOCK_TIMEOUT):\n",
     "        with contextlib.nullcontext():\n", "held_map_lock"),
    ("mark_before_the_lock", "story.py",
     "        try:\n            with knowledge_map.map_lock(worktree, story):\n",
     '        doc.write_text(_mark_completed(doc.read_text(encoding="utf-8")), encoding="utf-8")\n'
     "        try:\n            with knowledge_map.map_lock(worktree, story):\n",
     "refuses_complete_before_any_write"),
    ("complete_without_the_rows", "story.py",
     '                knowledge_map.reconcile(worktree, story_dir / f"{story}-knowledge-map.md",\n'
     '                                        changes)\n',
     "                pass\n", "rows_git_shows"),
    ("removed_document_gets_a_row", "knowledge_map.py",
     "            if not (tree / path).is_file():\n                continue\n", "", "rows_git_shows"),
    ("foreign_commits_taken", "knowledge_map.py",
     "            take = len(parents.split()) <= 1 and bool(pattern.match(subject))\n",
     "            take = True\n", "rows_git_shows"),
    ("rename_out_of_archive_not_created", "knowledge_map.py",
     "            carried = CREATED\n", "            pass\n", "net_state"),
]


@pytest.mark.parametrize("mutant", MAP_MUTANTS, ids=[m[0] for m in MAP_MUTANTS])
def test_map_mutant_is_killed(tmp_path: Path, mutant) -> None:
    _, module, span, replacement, selection = mutant
    src = _copy(tmp_path)
    green = _child(src, selection, SUITE)
    assert green.returncode == 0, f"positive control red:\n{green.stdout[-2000:]}"
    target = src / "ahabase" / module
    text = target.read_text(encoding="utf-8")
    assert text.count(span) == 1, f"mutant span occurs {text.count(span)} times: {span!r}"
    target.write_text(text.replace(span, replacement), encoding="utf-8")
    red = _child(src, selection, SUITE)
    assert red.returncode == 1, f"mutant survived (rc {red.returncode}):\n{red.stdout[-2000:]}"

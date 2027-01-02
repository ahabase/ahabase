"""The decision history's suite (AHA-0045: R1 the records, R2 the projection, R3 the precedent).

Every entry of every story document of an Epic is one record: where it
was asked, what was chosen, the precedent it names and the entry that
superseded it. The records are generated into the history document,
grouped by the capabilities each concerns; an open story's entry names
its precedent and its concerns, checked by validate.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from click.testing import CliRunner

from ahabase import decision, decision_history
from ahabase.cli import build_cli
from ahabase.epic import load
from ahabase.plugins import Registry

ROOT = Path(__file__).resolve().parents[1]
HISTORY = ROOT / "_grid4d/implementation/implementation-ahabase-decision-history.md"
# the story that carries this Epic's Precedent entries, wherever the window holds it
STORY = next(path for path in (ROOT / "_grid4d/story/AHA-0045.md",
                               ROOT / "_grid4d/story/history/AHA-0045.md") if path.is_file())


def _entry(n: int, title: str, answer: str = "", extra: str = "") -> str:
    lines = [f"**D-{n} - {title}** (context, 2026-12-01)", "",
             "- **Situation:** s",
             f"- **Question:** {title}?",
             "- **Options:**",
             "  - **A - first way** - enables: 1; excludes: 2; obliges: 3",
             "  - **B - second way** - enables: 4; excludes: 5; obliges: 6"]
    if answer:
        lines += [f"- **Answer:** {answer}", "- **Changed:** none"]
    return "\n".join(lines) + ("\n" + extra if extra else "") + "\n"


def _story(folder: Path, name: str, *entries_: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    body = f"# {name}: t\n\n## Notes\n\n"
    if entries_:
        body += "### Decisions\n\n" + "\n".join(entries_)
    (folder / f"{name}.md").write_text(body + "\n## References\n", encoding="utf-8")


def _grid(tmp_path: Path) -> Path:
    grid = tmp_path / "_grid4d"
    story = grid / "story"
    _story(story / "history", "DEMO-0001", _entry(1, "where it lives", "A (Human, 2026-12-02)"))
    _story(story, "DEMO-0002",
           _entry(1, "where it lives again", "B (Human, 2026-12-05)",
                  "- **Supersedes:** DEMO-0001 D-1\n- **Precedent:** DEMO-0001 D-1"),
           _entry(2, "still open"))
    _story(story, "DEMO-0003")  # no Decisions block
    (story / "DEMO-0002-tests.md").write_text(_entry(1, "not a story"), encoding="utf-8")
    _story(grid / "subepic" / "demo-sub" / "story", "DEMO-SUB-0001",
           _entry(1, "a subepic ask", "A (Human, 2026-12-03)"))
    return grid


def test_history_reads_every_story_document(tmp_path):
    keys = [r.key for r in decision.history(_grid(tmp_path))]
    assert keys == ["DEMO-0001 D-1", "DEMO-SUB-0001 D-1", "DEMO-0002 D-1", "DEMO-0002 D-2"]


def test_history_record_fields(tmp_path):
    record = {r.key: r for r in decision.history(_grid(tmp_path))}["DEMO-0002 D-1"]
    assert record.title == "where it lives again"
    assert record.asked == "2026-12-01"
    assert record.question == "where it lives again?"
    assert (record.chosen, record.chosen_name, record.answered) == ("B", "second way", "2026-12-05")
    assert record.precedent == "DEMO-0001 D-1"
    assert record.supersedes == "DEMO-0001 D-1"


def test_history_links_a_successor_from_another_story(tmp_path):
    record = {r.key: r for r in decision.history(_grid(tmp_path))}["DEMO-0001 D-1"]
    assert record.superseded_by == ["DEMO-0002 D-1"]


def test_history_supersession_inside_one_story(tmp_path):
    grid = tmp_path / "_grid4d"
    _story(grid / "story", "DEMO-0001", _entry(1, "first", "A (Human, 2026-12-02)"),
           _entry(2, "second", "B (Human, 2026-12-03)", "- **Supersedes:** D-1"))
    record = {r.key: r for r in decision.history(grid)}["DEMO-0001 D-1"]
    assert record.superseded_by == ["DEMO-0001 D-2"]


def test_history_open_entry_has_no_choice(tmp_path):
    record = {r.key: r for r in decision.history(_grid(tmp_path))}["DEMO-0002 D-2"]
    assert (record.chosen, record.chosen_name, record.answered) == (None, "", None)


def test_history_answer_naming_no_option_is_no_choice(tmp_path):
    grid = tmp_path / "_grid4d"
    _story(grid / "story", "DEMO-0001", _entry(1, "first", "Z (Human, 2026-12-02)"))
    record = decision.history(grid)[0]
    assert (record.chosen, record.answered) == (None, None)


def test_history_story_without_a_block_contributes_nothing(tmp_path):
    grid = tmp_path / "_grid4d"
    _story(grid / "story", "DEMO-0003")
    assert decision.history(grid) == []


# R2 - the projection

GROUPS = [("Core", ["alpha", "beta"]), ("Edge", ["gamma"])]
DOC = ("# h\n\n## Classification\n\n```yaml\n{classes}```\n\n## History\n\n"
       + decision_history.BEGIN + "\n" + decision_history.END + "\n")


def _records(tmp_path: Path) -> list[decision.Record]:
    grid = tmp_path / "_grid4d"
    _story(grid / "story" / "history", "DEMO-0001", _entry(1, "old", "A (Human, 2026-12-02)"))
    _story(grid / "story", "DEMO-0002",
           _entry(1, "new", "B (Human, 2026-12-05)",
                  "- **Supersedes:** DEMO-0001 D-1\n- **Concerns:** alpha, gamma"),
           _entry(2, "asked", "", "- **Concerns:** beta"))
    return decision.history(grid)


def _build(tmp_path: Path, classes: str = "DEMO-0001 D-1: alpha\n"):
    return decision_history.build(DOC.format(classes=classes), "h.md", _records(tmp_path), GROUPS)


def _section(block: str, name: str) -> str:
    return re.search(rf"^#### {name}\n(.*?)(?=^###|\Z)", block, re.MULTILINE | re.DOTALL).group(1)


def test_projection_groups_by_capability_under_the_index_headings(tmp_path):
    built = _build(tmp_path)
    assert built.findings == []
    headings = re.findall(r"^#{3,4} .*$", built.block, re.MULTILINE)
    assert headings == ["### Core", "#### alpha", "#### beta", "### Edge", "#### gamma"]
    alpha = _section(built.block, "alpha")
    assert alpha.index("DEMO-0001") < alpha.index("DEMO-0002")  # by answer date
    assert "DEMO-0002) D-1" in _section(built.block, "gamma")  # several capabilities, listed under each
    assert built.block.startswith("3 decisions in 2 stories: 1 in force, 1 superseded, 1 open;")


def test_projection_states_in_force_superseded_and_open(tmp_path):
    block = _build(tmp_path).block
    assert "| superseded by DEMO-0002 D-1 |" in _section(block, "alpha").splitlines()[3]
    assert "| B - second way | 2026-12-05 | - | in force |" in block
    assert "| - | - | - | open |" in _section(block, "beta")


def test_projection_is_idempotent_over_its_own_output(tmp_path):
    built = _build(tmp_path)
    once = decision_history.render(DOC.format(classes="DEMO-0001 D-1: alpha\n"), built.block, "h.md")
    again = decision_history.build(once, "h.md", _records(tmp_path), GROUPS)
    assert decision_history.render(once, again.block, "h.md") == once


@pytest.mark.parametrize("classes, finding", [
    ("", "DEMO-0001 D-1: classified nowhere"),
    ("DEMO-0001 D-1: alpha\nDEMO-0002 D-1: beta\n", "classifies DEMO-0002 D-1, which names its own concerns"),
    ("DEMO-0001 D-1: alpha\nDEMO-0009 D-1: beta\n", "classifies DEMO-0009 D-1, which is no entry"),
    ("DEMO-0001 D-1: [alpha, delta]\n", "DEMO-0001 D-1: concerns delta, which the capabilities index"),
])
def test_projection_classification_findings(tmp_path, classes, finding):
    built = _build(tmp_path, classes)
    assert [f for f in built.findings if finding in f], built.findings


def test_projection_own_concerns_win_over_a_classification(tmp_path):
    block = _build(tmp_path, "DEMO-0001 D-1: alpha\nDEMO-0002 D-1: beta\n").block
    assert "DEMO-0002) D-1" not in _section(block, "beta")
    assert "DEMO-0002) D-1" in _section(block, "gamma")


def test_projection_entry_with_only_undefined_capabilities_is_not_lost(tmp_path):
    block = _build(tmp_path, "DEMO-0001 D-1: delta\n").block
    assert "DEMO-0001) D-1" in block.split("### Not classified")[1]
    assert "#### delta" not in block


def test_projection_unclassified_entry_is_listed_apart(tmp_path):
    block = _build(tmp_path, "").block
    assert "### Not classified" in block
    assert "DEMO-0001) D-1" in block.split("### Not classified")[1]


def test_projection_classification_refused_not_guessed(tmp_path):
    with pytest.raises(decision_history.HistoryError, match="does not parse"):
        _build(tmp_path, "DEMO-0001 D-1: alpha\nDEMO-0001 D-1: beta\n")  # a duplicated key
    with pytest.raises(decision_history.HistoryError, match="not a mapping"):
        _build(tmp_path, "- alpha\n")
    for broken in ("```yaml\nDEMO-0001 D-1: alpha\n``", "``` yaml\nDEMO-0001 D-1: alpha\n```",
                   "DEMO-0001 D-1: alpha"):
        text = "# h\n\n## Classification\n\n" + broken + "\n\n## History\n"
        with pytest.raises(decision_history.HistoryError, match="no readable yaml fence"):
            decision_history.classification(text, "h.md")
    assert decision_history.classification("# h\n\n## Classification\n\n```yaml\n```\n", "h.md") == {}
    with pytest.raises(decision_history.HistoryError, match="unbalanced"):
        decision_history.render("no markers", "x", "h.md")


def test_projection_index_name_above_every_heading_stays_defined(tmp_path):
    (tmp_path / "_grid4d" / "ontology").mkdir(parents=True)
    (tmp_path / "_grid4d" / "story").mkdir()
    (tmp_path / "_grid4d" / "story" / "DEMO.md").write_text(
        "# DEMO\n\n> d\n\n**Type:** Epic\n**StoryPrefix:** DEMO-\n", encoding="utf-8")
    (tmp_path / "_grid4d" / "ontology" / "ontology-capabilities-index.md").write_text(
        "# C\n\n- **alpha** → [A](a) - x\n\n### Core\n\n- **beta** → [B](b) - y\n", encoding="utf-8")
    assert decision_history.index_groups(load(tmp_path)) == [("Ungrouped", ["alpha"]), ("Core", ["beta"])]


def test_projection_of_this_epic_is_current_and_every_entry_classified():
    [(path, current, wanted, built)] = decision_history.expected(load(ROOT))
    assert path == HISTORY
    assert current == wanted, "the history is stale - run `ahabase projection`"
    assert built.findings == []
    assert "### Not classified" not in current


def _copy(tmp_path: Path) -> Path:
    epic = tmp_path / "epic"
    shutil.copytree(ROOT, epic, ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", "dist"))
    return epic


def test_projection_stale_after_an_entry_is_added(tmp_path):
    epic = _copy(tmp_path)
    story = epic / STORY.relative_to(ROOT)
    story.write_text(story.read_text(encoding="utf-8").replace(
        "## References", _entry(9, "a later ask", "A (Human, 2027-01-02)",
                                "- **Precedent:** none\n- **Concerns:** decision-history") + "\n## References"),
        encoding="utf-8")
    runner, cli = CliRunner(), build_cli(Registry())
    stale = runner.invoke(cli, ["verify", "--root", str(epic)])
    assert stale.exit_code == 1 and "PROJECTION stale: decision history" in stale.output, stale.output
    copy = epic / HISTORY.relative_to(ROOT)
    before = copy.read_text(encoding="utf-8")
    check = runner.invoke(cli, ["projection", "--root", str(epic), "--check"])
    assert check.exit_code == 1 and copy.read_text(encoding="utf-8") == before  # --check writes nothing
    assert runner.invoke(cli, ["projection", "--root", str(epic)]).exit_code == 0
    assert "AHA-0045) D-9 - a later ask" in copy.read_text(encoding="utf-8")
    assert "projections: current" in runner.invoke(cli, ["verify", "--root", str(epic)]).output


# R3 - the precedent and the concerns of a new ask

CAPABILITIES = {"alpha", "beta"}


def _links(tmp_path: Path, extra: str, completed: bool = False) -> list[str]:
    records = _records(tmp_path)
    text = "# DEMO-0003: t\n\n## Notes\n\n### Decisions\n\n" + _entry(1, "now", "", extra) + "\n## References\n"
    return decision.check_links(text, "DEMO-0003", records, CAPABILITIES, completed)


@pytest.mark.parametrize("extra", [
    "- **Precedent:** none\n- **Concerns:** alpha",
    "- **Precedent:** DEMO-0002 D-1\n- **Concerns:** alpha, beta",
    "- **Precedent:** DEMO-0001 D-1.\n- **Concerns:** `alpha`.",
])
def test_precedent_and_concerns_that_resolve_hold(tmp_path, extra):
    assert _links(tmp_path, extra) == []


@pytest.mark.parametrize("extra, finding", [
    ("- **Concerns:** alpha", "D-1: no precedent"),
    ("- **Precedent:** the earlier one\n- **Concerns:** alpha", "'Precedent' reads <STORY> D-<k>, D-<k> or none"),
    ("- **Precedent:** DEMO-0009 D-1\n- **Concerns:** alpha", "precedent DEMO-0009 D-1 is no earlier entry"),
    ("- **Precedent:** D-1\n- **Concerns:** alpha", "precedent D-1 is no earlier entry"),
    ("- **Precedent:** DEMO-0002 D-2\n- **Concerns:** alpha", "precedent DEMO-0002 D-2 is still open"),
    ("- **Precedent:** none", "D-1: no concerns"),
    ("- **Precedent:** none\n- **Concerns:** alpha, delta", "concerns delta, which the capabilities index"),
])
def test_precedent_and_concerns_findings(tmp_path, extra, finding):
    problems = _links(tmp_path, extra)
    assert [p for p in problems if finding in p], problems


def test_precedent_naming_the_entry_itself_is_no_earlier_entry(tmp_path):
    text = "# DEMO-0002: t\n\n## Notes\n\n### Decisions\n\n" + _entry(
        1, "new", "B (Human, 2026-12-05)", "- **Precedent:** D-1\n- **Concerns:** alpha") + "\n## References\n"
    problems = decision.check_links(text, "DEMO-0002", _records(tmp_path), CAPABILITIES, False)
    assert problems == ["D-1: precedent D-1 is no earlier entry"]


def test_precedent_an_epic_without_an_index_names_no_concerns(tmp_path):
    records = _records(tmp_path)
    text = "# DEMO-0003: t\n\n## Notes\n\n### Decisions\n\n" + _entry(1, "now") + "\n## References\n"
    assert decision.check_links(text, "DEMO-0003", records, None, False) == [
        "D-1: no precedent - name the earlier entry it repeats, or none after searching the decision history"]


def test_precedent_validate_of_an_epic_whose_index_defines_none(tmp_path):
    from ahabase import grid4d
    grid = tmp_path / "_grid4d"
    (grid / "ontology").mkdir(parents=True)
    (grid / "ontology" / "ontology-capabilities-index.md").write_text("# Capabilities\n", encoding="utf-8")
    (grid / "story").mkdir()
    (grid / "story" / "DEMO.md").write_text(
        "# DEMO\n\n> d\n\n**Type:** Epic\n**StoryPrefix:** DEMO-\n", encoding="utf-8")
    _story(grid / "story", "DEMO-0001", _entry(1, "now"))
    details = [f.detail for f in grid4d.validate(load(tmp_path)) if f.rule == "decision"]
    assert any("no precedent" in d for d in details), details
    assert not any("concerns" in d for d in details), details


def test_precedent_a_completed_story_is_not_rejudged(tmp_path):
    assert _links(tmp_path, "", completed=True) == []


def test_precedent_validate_reports_an_open_storys_entry(tmp_path):
    epic = _copy(tmp_path)
    archived = epic / STORY.relative_to(ROOT)
    # opened again in the copy: a completed story is a record and is not re-judged,
    # and an open story lives in story/, wherever the window has moved it
    story = epic / "_grid4d/story" / STORY.name
    text = archived.read_text(encoding="utf-8").replace("**Status:** completed", "**Status:** in_progress")
    archived.unlink()
    story.write_text(text.replace("- **Precedent:** none\n- **Concerns:** decision-history, grid4d-format\n", ""),
                     encoding="utf-8")
    run = CliRunner().invoke(build_cli(Registry()), ["validate", "--root", str(epic)])
    assert run.exit_code == 1, run.output
    assert "D-2: no precedent" in run.output and "D-2: no concerns" in run.output, run.output


def test_precedent_the_pattern_names_the_fields():
    pattern = (ROOT / "src/ahabase/patterns/story.md").read_text(encoding="utf-8")
    assert "Precedent (" in pattern and "Concerns (" in pattern


MUTANTS = {
    "history: successor not linked": ("by_key[record.supersedes].superseded_by.append(record.key)", "pass"),
    "projection: own concerns shadowed": ("names = own or declared.get(record.key, [])",
                                          "names = declared.get(record.key, []) or own"),
    "projection: undefined capability placed": ("valid = [name for name in names if name in known]",
                                                "valid = list(names)"),
    "projection: nowhere not reported": ("        if not names:\n            findings", "        if False:\n            findings"),
    "projection: unreadable fence read as absent": ("        raise HistoryError(f\"{source}: the classification carries no readable",
                                                    "        return {}\n        raise HistoryError(f\"{source}: the classification carries no readable"),
    "projection: name above the headings dropped": ("        if name:\n            if not groups:", "        if name and groups:\n            if not groups:"),
    "precedent: open entry accepted": ("            elif key not in answered:", "            elif False:"),
    "precedent: self accepted": ('elif key == f"{story} {tag}" or key not in known:', "elif key not in known:"),
    "concerns: undefined accepted": ("            if name not in capabilities:", "            if False:"),
}


@pytest.mark.parametrize("name", sorted(MUTANTS))
def test_mutant_is_killed(name, tmp_path):
    old, new = MUTANTS[name]
    shutil.copytree(ROOT / "src", tmp_path / "src")
    hits = [p for p in (tmp_path / "src/ahabase").glob("decision*.py") if old in p.read_text(encoding="utf-8")]
    assert len(hits) == 1 and hits[0].read_text(encoding="utf-8").count(old) == 1, f"mutant {name!r} no longer applies"
    hits[0].write_text(hits[0].read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
    env = {**os.environ, "PYTHONPATH": str(tmp_path / "src"), "PYTHONDONTWRITEBYTECODE": "1"}
    run = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(Path(__file__)),
                          "-k", "not mutant_is_killed and not stale_after and not validate_reports"],
                         cwd=tmp_path, env=env, capture_output=True, text=True, encoding="utf-8")
    assert run.returncode == 1 and " failed" in run.stdout, f"mutant {name!r} survived:\n{run.stdout}"

"""The decision history's suite (AHA-0045, R1).

Every entry of every story document of an Epic is one record: where it
was asked, what was chosen, the precedent it names and the entry that
superseded it.
"""

from __future__ import annotations

from pathlib import Path

from ahabase import decision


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

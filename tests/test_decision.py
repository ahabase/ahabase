"""The decision check's suite (AHA-0038, R5; the picture: AHA-0039, R4).

Each shape violation of a ``### Decisions`` entry is reported, and a
well-formed entry holds; the check folds into ``validate``.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from ahabase import decision, grid4d
from ahabase.epic import load

IDENTITY = "# DEMO\n\n> d\n\n**Type:** Epic\n**StoryPrefix:** DEMO-\n\n## Overview\n\no\n"

GOOD = """## Notes

### Decisions

<!-- **D-9 - guidance, not an entry** -->

**D-1 - where it lives** (pre-story ask, 2026-12-29)

- **Situation:** a table of option -> consequences

  | | A | B |
  |---|---|---|
  | lives | here | there |

- **Question:** Where does it live?
- **Options:**
  - **A - here** - enables: x; excludes: y;
    obliges: z
  - **B - there** - enables: p; excludes: q; obliges: r
- **Answer:** A (Human, 2026-12-29)
- **Changed:** `doc.md`

**D-2 - a second thought** (2026-12-30)

- **Situation:** s

  ```
  A -> 1   B -> 4
  ```
- **Question:** Again?
- **Options:**
  - **A - yes** - enables: 1; excludes: 2; obliges: 3
  - **B - no** - enables: 4; excludes: 5; obliges: 6
- **Answer:** B (Human, 2026-12-30)
- **Changed:** none
- **Supersedes:** D-1

## References
"""


def _check(text: str, tmp_path: Path, completed: bool = False) -> list[str]:
    (tmp_path / "doc.md").write_text("x", encoding="utf-8")
    return decision.check(text, tmp_path, tmp_path, completed)


def test_a_well_formed_block_holds(tmp_path: Path) -> None:
    assert _check(GOOD, tmp_path) == []


def test_no_block_holds(tmp_path: Path) -> None:
    assert _check("## Notes\n\nnothing asked\n", tmp_path) == []


def test_comment_is_not_an_entry_and_block_ends_at_heading() -> None:
    found = decision.entries(decision.block(GOOD) or "")
    assert [e.number for e in found] == [1, 2]
    assert found[0].options[0][1].endswith("obliges: z")  # continuation joined


@pytest.mark.parametrize("old, new, expected", [
    ("**D-2 - a second", "**D-3 - a second", "D-3: numbered out of sequence (expected D-2)"),
    ("- **Situation:** s\n\n  ```\n  A -> 1   B -> 4\n  ```\n", "", "D-2: no situation"),
    ("Again?", "Again", "D-2: the question does not end in '?'"),
    ("  - **B - no** - enables: 4; excludes: 5; obliges: 6\n", "",
     "D-2: 1 option(s) - an ask offers at least two"),
    ("excludes: 5; obliges: 6", "excludes: 5", "D-2: option B names no 'obliges'"),
    ("enables: 4; excludes: 5; obliges: 6", "enables: 1; excludes: 2; obliges: 3",
     "D-2: options A and B carry identical consequences"),
    ("- **Answer:** B (Human, 2026-12-30)", "- **Answer:** C (Human, 2026-12-30)",
     "D-2: the answer names no option"),
    ("B (Human, 2026-12-30)", "B (Human)", "D-2: the answer carries no date"),
    ("- **Changed:** none\n", "", "D-2: answered but says nothing of what it changed"),
    ("- **Changed:** none", "- **Changed:** the docs", "D-2: 'Changed' names no path"),
    ("- **Changed:** none", "- **Changed:** `missing.md`",
     "D-2: changed path does not exist: missing.md"),
    ("- **Changed:** none", "- **Changed:** `/etc/hosts`",
     "D-2: changed path leaves the Epic: /etc/hosts"),
    ("- **Changed:** none", "- **Changed:** `../outside.md`",
     "D-2: changed path leaves the Epic: ../outside.md"),
    ("- **Supersedes:** D-1", "- **Supersedes:** D-2", "D-2: supersedes D-2, no earlier entry"),
    ("- **Supersedes:** D-1", "- **Supersedes:** the first", "D-2: 'Supersedes' reads"),
    ("- **Supersedes:** D-1", "- **Supersedes:** DEMO-0007 D-1",
     "D-2: supersedes DEMO-0007 D-1, which does not exist"),
])
def test_each_violation_is_reported(tmp_path: Path, old: str, new: str, expected: str) -> None:
    assert old in GOOD
    problems = _check(GOOD.replace(old, new, 1), tmp_path)
    assert any(p.startswith(expected) for p in problems), problems


def test_unindented_prose_ends_the_entry_fields(tmp_path: Path) -> None:
    """A paragraph after the bullets is not a continuation of the last field
    (measured on AHA-0038: an out-of-scope note read as a changed path)."""
    text = GOOD.replace("- **Supersedes:** D-1\n", "- **Supersedes:** D-1\n\nA note `nowhere.md`.\n", 1)
    assert _check(text, tmp_path) == []


@pytest.mark.parametrize("hidden", [
    "<!--\n## hidden heading\n-->\n",
    "```\n## Example heading inside a fence\n```\n",
    "~~~\n## tilde fence\n~~~\n",
])
def test_a_heading_inside_a_comment_or_fence_does_not_end_the_block(tmp_path: Path, hidden: str) -> None:
    """A heading-like line in a comment or fence is skipped, so later entries
    are still checked (review of AHA-0038: it ended the block, a false green)."""
    text = GOOD.replace("**D-1 - where", hidden + "\n**D-1 - where", 1).replace("Again?", "Again", 1)
    assert _check(text, tmp_path) == ["D-2: the question does not end in '?'"]


@pytest.mark.parametrize("decoy", [
    "```\n### Decisions\n```\n\n",
    "<!-- ### Decisions -->\n<!--\n### Decisions\n-->\n\n",
])
def test_a_decisions_heading_inside_a_comment_or_fence_does_not_start_the_block(
        tmp_path: Path, decoy: str) -> None:
    """A decoy heading before the real block is skipped (review home-6385, note 1)."""
    text = decoy + GOOD.replace("Again?", "Again", 1)
    assert _check(text, tmp_path) == ["D-2: the question does not end in '?'"]


def test_open_ask_is_a_finding_only_once_completed(tmp_path: Path) -> None:
    text = GOOD.replace("- **Answer:** B (Human, 2026-12-30)\n", "", 1).replace(
        "- **Changed:** none\n", "", 1)
    assert _check(text, tmp_path) == []
    assert _check(text, tmp_path, completed=True) == ["D-2: unanswered in a completed story"]


D2_PICTURE = "- **Situation:** s\n\n  ```\n  A -> 1   B -> 4\n  ```\n"
NO_PICTURE = "D-2: the situation carries no picture"


@pytest.mark.parametrize("situation", [
    "- **Situation:** s\n\n  | | A | B |\n  |---|---|---|\n  | x | 1 | 4 |\n",
    "- **Situation:** s\n\n  | A | B |\n  |:--|--:|\n",
    "- **Situation:** s\n\n  ~~~\n  A -> 1\n  ~~~\n",
    "- **Situation:** s\n\n  ![the options](pictures/d2.png)\n",
    "- **Situation:** s\n\n  a | b\n  --- | ---\n  1 | 4\n",  # no outer pipes (review home-6402, 3)
    "- **Situation:** s\n\n  plain header\n  | --- |\n  1\n",  # one column, pipeless header (home-6405)
    "- **Situation:** s\n\n  | `a|b` | c |\n  |---|---|---|\n",  # GFM splits the code span's pipe (home-6412)
    "- **Situation:** s\n\n  `A` | `B`\n  --- | ---\n  1 | 2\n",  # code-span edge cells, no outer pipes (home-6413)
])
def test_each_picture_form_holds(tmp_path: Path, situation: str) -> None:
    """AHA-0039, R4: a table, a fence or an image resolving inside the Epic."""
    (tmp_path / "pictures").mkdir()
    (tmp_path / "pictures" / "d2.png").write_bytes(b"png")
    assert _check(GOOD.replace(D2_PICTURE, situation, 1), tmp_path) == []


@pytest.mark.parametrize("situation", [
    "- **Situation:** s, words only\n",
    "- **Situation:** s\n\n| | A | B |\n|---|---|---|\n| x | 1 | 4 |\n\n",  # column 0
    "- **Situation:** s\n\n  ![gone](pictures/missing.png)\n",
    "- **Situation:** s\n\n  ![outside](../outside.png)\n",
    "- **Situation:** s\n\n  ![remote](https://example.org/d2.png)\n",
    "- **Situation:** s | no separator | row\n",
    "- **Situation:** s, prose naming |---| inline\n",  # a cell token, no row (review home-6402, 3)
    "- **Situation:** s\n\n  | a | b | c |\n  |---|---|\n",  # column count differs
    "- **Situation:** s\n\n  ```\n  an unclosed fence\n",
    "- **Situation:** s, inline ```code``` only\n",
    "- **Situation:** s\n\n  plain header\n  ---\n  1\n",  # setext underline, no pipe: no table
    "- **Situation:** s\n\n  plain text\n  | `x` --- |\n",  # no delimiter row (home-6412)
    "- **Situation:** s\n\n  ````\n  code\n  ```\n",  # a shorter line does not close the fence (home-6417)
    "- **Situation:** s\n\n  `| a | b |`\n  `|---|---|`\n",  # inline code (review home-6404, N1)
])
def test_a_situation_without_a_picture_is_reported(tmp_path: Path, situation: str) -> None:
    (tmp_path.parent / "outside.png").write_bytes(b"png")
    problems = _check(GOOD.replace(D2_PICTURE, situation, 1), tmp_path)
    assert [p for p in problems if p.startswith("D-2")] == [problems[0]]
    assert problems[0].startswith(NO_PICTURE), problems


def test_a_completed_story_is_not_re_judged_for_its_picture(tmp_path: Path) -> None:
    """D-1 of AHA-0039, option C: records stay true - an old ask gets no picture afterwards."""
    text = GOOD.replace(D2_PICTURE, "- **Situation:** s, words only\n", 1)
    assert _check(text, tmp_path, completed=True) == []
    assert _check(text, tmp_path, completed=False)[0].startswith(NO_PICTURE)


def test_cross_story_supersession_resolves_in_history(tmp_path: Path) -> None:
    (tmp_path / "history").mkdir()
    (tmp_path / "history" / "DEMO-0007.md").write_text(GOOD, encoding="utf-8")
    text = GOOD.replace("- **Supersedes:** D-1", "- **Supersedes:** DEMO-0007 D-2", 1)
    assert _check(text, tmp_path) == []


def test_a_changed_story_path_resolves_after_its_archival(tmp_path: Path) -> None:
    """The archive moves a completed set into history/; a record naming the
    path it had stays true (AHA-0040: AHA-0039 D-1 named AHA-0037.md)."""
    story = tmp_path / "_grid4d" / "story"
    (story / "history").mkdir(parents=True)
    (story / "history" / "DEMO-0007.md").write_text("x", encoding="utf-8")
    text = GOOD.replace("- **Changed:** none", "- **Changed:** `_grid4d/story/DEMO-0007.md`", 1)
    assert _check(text, tmp_path) == []
    gone = GOOD.replace("- **Changed:** none", "- **Changed:** `_grid4d/story/DEMO-0008.md`", 1)
    assert any("changed path does not exist" in p for p in _check(gone, tmp_path))
    elsewhere = GOOD.replace("- **Changed:** none", "- **Changed:** `_grid4d/idea/DEMO-0007.md`", 1)
    (tmp_path / "_grid4d" / "idea" / "history").mkdir(parents=True)
    (tmp_path / "_grid4d" / "idea" / "history" / "DEMO-0007.md").write_text("x", encoding="utf-8")
    assert any("changed path does not exist" in p for p in _check(elsewhere, tmp_path))


def test_the_check_folds_into_validate(tmp_path: Path) -> None:
    grid = tmp_path / "_grid4d" / "story"
    grid.mkdir(parents=True)
    (grid / "DEMO.md").write_text(IDENTITY, encoding="utf-8")
    story = (f"# DEMO-0001: t\n\n> s\n\n**Type:** default\n**Epic:** [DEMO](DEMO)\n"
             f"**Status:** in_progress\n\n## Goal\n\ng\n\n## Requirements\n\nr\n\n"
             f"## Acceptance Criteria\n\n- [ ] R1\n\n"
             + GOOD.replace("Again?", "Again", 1).replace("- **Changed:**", "- **Precedent:** none\n- **Changed:**"))
    (grid / "DEMO-0001.md").write_text(story, encoding="utf-8")
    (tmp_path / "doc.md").write_text("x", encoding="utf-8")
    findings = [f for f in grid4d.validate(load(tmp_path)) if f.rule == "decision"]
    assert [(f.path, f.detail) for f in findings] == [
        ("_grid4d/story/DEMO-0001.md", "D-2: the question does not end in '?'")]


def test_the_package_story_pattern_carries_the_block() -> None:
    template = (Path(decision.__file__).parent / "patterns" / "story.md").read_text(encoding="utf-8")
    assert decision.block(template) is not None
    assert "Ask only when the consequences differ" in template
    assert "### Decisions" not in grid4d._sections(template)  # an H3: no new required section


def test_a_story_minted_from_the_pattern_carries_the_block() -> None:
    """The mint's fill keeps the Decisions block (R4: a minted story carries it)."""
    template = (Path(decision.__file__).parent / "patterns" / "story.md").read_text(encoding="utf-8")
    minted = grid4d.fill(template, {"STORY": "DEMO-0001", "TITLE": "t", "EPIC": "DEMO",
                                    "TYPE": "default", "STATUS": "in_progress", "DATE": "2026-12-29"})
    assert decision.block(minted) is not None
    assert "Ask only when the consequences differ" in minted

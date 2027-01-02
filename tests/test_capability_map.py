"""The development capability map is a projection of its declared needs (AHA-0040, AHA-0042)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from click.testing import CliRunner

from ahabase import capability_map
from ahabase.cli import build_cli
from ahabase.epic import load
from ahabase.plugins import Registry

ROOT = Path(__file__).resolve().parents[1]
MAP = ROOT / "_grid4d/implementation/implementation-ahabase-development-capability-map.md"
ROW = re.compile(r"^\| (\d+) \|")


def main_cli():
    """The CLI with the package's commands only (no installed plugin)."""
    return build_cli(Registry())

# The AHA-0040 map at main 81b04cdc: need text -> (coverage word, base-capability cell),
# for every row AHA-0042 R4 does not correct.
UNCHANGED = {
    "Mint a story: number, worktree, branch, story set": ("provided", "story-lifecycle"),
    "Validate the knowledge tree: folders, identity, naming, decision shape": ("provided", "grid4d-format"),
    "Verify lineage, capability vocabulary and inward links":
        ("provided", "lineage-validation, capability-vocabulary, link-containment"),
    "Validate a document against its pattern as it is written": ("partial", "grid4d-format"),
    "Record the knowledge a story consumes into its knowledge map": ("provided", "knowledge-map-logging"),
    "Run a story's test rows, fill the Execution table, stamp the head": ("provided", "story-test-runner"),
    "A Status-line vocabulary for issues and ideas": ("missing", "-"),
    "Chat between seats: send, list, show, read, digest, watch": ("missing", "-"),
    "Review requests and verdicts bound to a tip": ("partial", "review-board"),  # AHA-0044
    "The story team log: join a seat with its role": ("missing", "-"),
    "Review seats derived from the chat log": ("partial", "review-board"),  # AHA-0044
    "The board of open asks": ("missing", "-"),
    "Complete: mark, merge, archive beyond the window, remove the worktree": ("provided", "story-lifecycle"),
    "The completion gate: test rows run, story set present, trees clean":
        ("provided", "story-lifecycle, story-test-runner"),
    "Validate the tree as the archive will leave it, before completing": ("provided", "story-lifecycle"),
    "Release: the version tag, the hosted release, the push": ("provided", "story-lifecycle"),  # AHA-0046
    "The artifact map of a completed story": ("provided", "artifact-map"),
    "Git credentials for pushes from the safe": ("provided", "secrets-door"),
    "The pre-push guard: the pinned remote must match the push URL": ("missing", "-"),
    "The session start: status and the recovery pack after a compaction": ("missing", "-"),
    "The stop panel: what the story waits for and what it is ready for": ("missing", "-"),
    "Sensor readings of the instance at completion": ("missing", "-"),
    "Model access paths": ("provided", "llm-paths"),
}

NEEDS = """## Needs

```yaml
groups:
  - title: G
    needs:
      - need: Whole
        use: every story
        priority: "8"
        parts:
          - {part: a, by: alpha}
      - need: Half
        use: occasional
        priority: none
        parts:
          - {part: a, by: alpha}
          - {part: b part}
      - need: None
        use: occasional
        priority: "5"
        parts:
          - {part: c part}
outside:
  - {capability: beta, reason: a layer under alpha}
```
"""
DOC = f"# Map\n\n<!-- capability-map:begin -->\n<!-- capability-map:end -->\n\n{NEEDS}"


def _rows(text: str) -> list[list[str]]:
    return [[c.strip() for c in line.split("|")[1:-1]]
            for line in text.splitlines() if ROW.match(line)]


def _build(doc: str = DOC, index=("alpha", "beta"), code=("alpha", "beta")):
    return capability_map.build(doc, "map.md", list(index), set(code))


def test_coverage_is_derived_from_the_parts() -> None:
    built = _build()
    rows = _rows(built.block)
    assert [r[3] for r in rows] == ["provided", "partial - not provided: b part", "missing"]
    assert [r[4] for r in rows] == ["alpha", "alpha", "-"]
    assert "The base provides 1 of the 3 rows and part of 1 more." in built.block
    assert built.findings == []
    assert _build().block == built.block  # the same bytes on every run


def test_mutant_a_part_losing_its_capability_flips_the_row() -> None:
    mutant = DOC.replace("- {part: a, by: alpha}\n      - need: Half", "- {part: a}\n      - need: Half", 1)
    assert mutant != DOC
    assert _rows(_build(mutant).block)[0][3] == "missing"


@pytest.mark.parametrize("index, code, finding", [
    (("beta",), ("alpha", "beta"), "'alpha' is not defined"),
    (("alpha", "beta"), ("beta",), "no code declares it"),
])
def test_mutant_an_undefined_or_undeclared_capability_covers_nothing(index, code, finding) -> None:
    built = _build(index=index, code=code)
    assert _rows(built.block)[0][3] == "missing"
    assert any(finding in line for line in built.findings), built.findings


def test_completeness_every_index_capability_is_accounted_for() -> None:
    built = _build(index=("alpha", "beta", "gamma"), code=("alpha", "beta", "gamma"))
    assert built.findings == ["unaccounted: 'gamma' is defined in the index but no row names it "
                              "and it is not declared outside"]
    no_reason = _build(DOC.replace("reason: a layer under alpha", "reason: ''"))
    assert no_reason.findings == ["outside: 'beta' carries no reason"]
    both = _build(DOC.replace("- {part: c part}", "- {part: c part, by: beta}"))
    assert "outside: 'beta' is also named by a row" in both.findings


def test_markers_and_declaration_are_refused_not_guessed() -> None:
    with pytest.raises(capability_map.MapError, match="unbalanced"):
        capability_map.render(DOC + "<!-- capability-map:end -->", "x", "map.md")
    with pytest.raises(capability_map.MapError, match="does not parse"):
        _build(DOC.replace("priority: none", "priority: none\n        priority: 5"))
    with pytest.raises(capability_map.MapError, match="no fenced yaml"):
        _build(DOC.split("## Needs")[0])


def test_the_map_is_current_and_complete_at_the_tip() -> None:
    [(path, current, wanted, built)] = capability_map.expected(load(ROOT))
    assert path == MAP
    assert current == wanted, "the map is stale - run `ahabase projection`"
    assert built.findings == []


def test_the_projection_keeps_every_row_r4_does_not_correct() -> None:
    rows = {r[1]: (r[3].split(" ")[0], r[4]) for r in _rows(MAP.read_text(encoding="utf-8"))}
    assert {need: rows.get(need) for need in UNCHANGED} == UNCHANGED


def test_verify_reports_a_stale_map(tmp_path: Path) -> None:
    import shutil
    epic = tmp_path / "epic"
    shutil.copytree(ROOT, epic, ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", "dist"))
    copy = epic / MAP.relative_to(ROOT)
    copy.write_text(copy.read_text(encoding="utf-8").replace("| 1 | Mint", "| 1 | Hand-edited"),
                    encoding="utf-8")
    runner = CliRunner()
    stale = runner.invoke(main_cli(), ["verify", "--root", str(epic)])
    assert stale.exit_code == 1 and "PROJECTION stale: capability map" in stale.output
    edited = copy.read_text(encoding="utf-8")
    check = runner.invoke(main_cli(), ["projection", "--root", str(epic), "--check"])
    assert check.exit_code == 1 and "stale in" in check.output
    assert copy.read_text(encoding="utf-8") == edited  # --check writes nothing
    assert runner.invoke(main_cli(), ["projection", "--root", str(epic)]).exit_code == 0
    current = runner.invoke(main_cli(), ["verify", "--root", str(epic)])
    assert "projections: current" in current.output, current.output


def test_a_capability_the_code_stops_declaring_turns_its_row_missing(tmp_path: Path) -> None:
    import shutil
    epic = tmp_path / "epic"
    shutil.copytree(ROOT, epic, ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", "dist"))
    declaring = [path for path in (epic / "src/ahabase").rglob("*.py")
                 if re.search(r"Capability:\s*health-report\b", path.read_text(encoding="utf-8"))]
    assert declaring, "no module declares health-report"
    for path in declaring:
        path.write_text(re.sub(r"Capability:\s*health-report\b", "Capability: cli-command",
                               path.read_text(encoding="utf-8")), encoding="utf-8")
    runner = CliRunner()
    verify = runner.invoke(main_cli(), ["verify", "--root", str(epic)])
    assert verify.exit_code == 1, verify.output
    assert "'health-report' is defined but no code declares it" in verify.output
    assert "PROJECTION stale: capability map" in verify.output
    runner.invoke(main_cli(), ["projection", "--root", str(epic)])
    rows = {r[1]: r[3] for r in _rows((epic / MAP.relative_to(ROOT)).read_text(encoding="utf-8"))}
    assert rows["Installation health: the doctor report"] == "missing"


MUTANTS = {
    "completeness skipped": ("        if name not in accounted:", "        if False:"),
    "code declaration ignored": ("if by and by in known and by in code_names:", "if by and by in known:"),
    "partial counted as provided": ("            elif covered:\n", "            elif False:\n"),
    "outside reason ignored": ("        if not str(entry.get(\"reason\") or \"\").strip():",
                               "        if False:"),
}


@pytest.mark.parametrize("name", sorted(MUTANTS))
def test_mutant_is_killed(name: str, tmp_path: Path) -> None:
    import os
    import shutil
    import subprocess
    import sys
    old, new = MUTANTS[name]
    shutil.copytree(ROOT / "src", tmp_path / "src")
    module = tmp_path / "src/ahabase/capability_map.py"
    text = module.read_text(encoding="utf-8")
    assert text.count(old) == 1, f"mutant {name!r} no longer applies"
    module.write_text(text.replace(old, new), encoding="utf-8")
    env = {**os.environ, "PYTHONPATH": str(tmp_path / "src"), "PYTHONDONTWRITEBYTECODE": "1"}
    run = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                          str(Path(__file__)), "-k", "not mutant_is_killed and not verify_reports and not stops_declaring"],
                         cwd=tmp_path, env=env, capture_output=True, text=True, encoding="utf-8")
    assert run.returncode == 1 and " failed" in run.stdout, f"mutant {name!r} survived:\n{run.stdout}"

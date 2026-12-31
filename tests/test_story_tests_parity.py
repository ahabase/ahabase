"""The story test runner against the recorded reference (AHA-0041 R3, the cold leg).

The live parity runs on a development machine, where the reference
runner is installed (its harness is kept off the public tree). A cold export has no
reference runner, so this suite compares the base runner against a
recording of the reference's static records over this repository's own
story tests files - every value digested (sha256, 16 hex), the source
commit named in the fixture - and the hermetic fixture rows' outcomes in
both frames. Each compared dimension has its red control: a planted
difference in that dimension is reported.

Capability: story-test-runner
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
from pathlib import Path

import pytest

from ahabase import story_tests as st
from ahabase.story_tests.command import expand_variables, shell_script
from ahabase.story_tests.context import execution_cwd, grid_anchor
from ahabase.story_tests.expectations import Judging, definition_failures

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "story-tests-reference.json").read_text(encoding="utf-8"))
VARIABLES = {name: name for name in FIXTURE["variables"]}
ROW_DIMS = ("fields", "problems", "pipefail", "definition_failures", "expanded", "script", "cwd")
FILE_DIMS = ("definition_error", "pipeline_warnings")


def _digest(value) -> str:
    text = json.dumps(value, sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def _locate(name: str) -> Path:
    """A story tests file by name: in story/ or story/history/ (it moves at archive)."""
    for folder in ("story", "story/history"):
        path = ROOT / "_grid4d" / folder / name
        if path.exists():
            return path
    raise AssertionError(f"{name} is in neither story/ nor story/history/")


def base_record(path: Path) -> dict:
    """The base's static record of a file, digested like the recording."""
    content = path.read_text(encoding="utf-8")
    error = st.definition_error(content)
    rec = {"definition_error": error, "pipeline_warnings": None, "rows": []}
    if not error:
        rec["pipeline_warnings"] = st.pipeline_warnings(content)
        anchor = grid_anchor(path)
        ctx = Judging.of(anchor, VARIABLES, ())
        for spec in st.parse_tests(st.extract_yaml_block(content)):
            fields = dataclasses.asdict(spec)
            problems, pipefail = list(fields.pop("problems")), fields.pop("pipefail")
            expanded = expand_variables(spec.command, anchor, VARIABLES)
            cwd = execution_cwd(spec, anchor)
            rec["rows"].append({
                "name": spec.name,
                "fields": json.dumps(fields, sort_keys=True, default=str),
                "problems": problems, "pipefail": pipefail,
                "definition_failures": definition_failures(spec, ctx),
                "expanded": expanded, "script": list(shell_script(expanded, spec.pipefail)),
                "cwd": cwd.as_posix() if cwd else None})
    # Posix paths on every OS: the recording was made on POSIX, and a native
    # Windows path differs in every separator (AHA-0043).
    rec = json.loads(json.dumps(rec).replace(ROOT.as_posix(), "<tree>"))
    out = {k: _digest(rec[k]) for k in FILE_DIMS}
    out["rows"] = [{"name": r["name"], **{k: _digest(r[k]) for k in ROW_DIMS}} for r in rec["rows"]]
    return out


def compare(ref: dict, base: dict) -> list[str]:
    out = [f"{d}" for d in FILE_DIMS if ref[d] != base[d]]
    if [r["name"] for r in ref["rows"]] != [r["name"] for r in base["rows"]]:
        return out + ["rows"]
    for r, b in zip(ref["rows"], base["rows"]):
        out += [f"{r['name']}.{d}" for d in ROW_DIMS if r[d] != b[d]]
    return out


def test_fixture_names_its_source_and_population():
    assert len(FIXTURE["reference_commit"]) == 40
    assert len(FIXTURE["files"]) >= 40
    assert set(FIXTURE["fixture_rows"]) == {"FIX-0001-tests.md", "FIX-0002-tests.md"}


def test_base_matches_the_recorded_reference():
    """Zero differences over every recorded file whose bytes are unchanged."""
    compared, rows, differences = 0, 0, {}
    for name, ref in FIXTURE["files"].items():
        path = _locate(name)
        assert hashlib.sha256(path.read_bytes()).hexdigest() == ref["sha256"], (
            f"{name} changed since the recording - re-record the fixture")
        diff = compare(ref, base_record(path))
        if diff:
            differences[name] = diff
        compared += 1
        rows += len(ref["rows"])
    print(f"cold parity: {compared} files, {rows} rows, {len(differences)} differing")
    assert differences == {}
    assert compared == len(FIXTURE["files"])


@pytest.mark.parametrize("dim", FILE_DIMS + ROW_DIMS)
def test_a_planted_difference_is_reported(dim):
    """The red control of each compared dimension."""
    name = next(n for n, r in FIXTURE["files"].items() if r["rows"])
    ref = json.loads(json.dumps(FIXTURE["files"][name]))
    target = ref if dim in FILE_DIMS else ref["rows"][0]
    target[dim] = "planted"
    diff = compare(ref, base_record(_locate(name)))
    assert diff and all(d.endswith(dim) for d in diff)


def _run_fixture(tmp_path: Path, name: str):
    entry = FIXTURE["fixture_rows"][name]
    path = tmp_path / "fixture" / "_grid4d" / "story" / name
    path.parent.mkdir(parents=True)
    path.write_text(entry["content"] + "## Execution\n\n| Test | Status | Date |\n|------|--------|------|\n", encoding="utf-8")
    results, code = st.run_tests_from_file(path, variables=VARIABLES)
    return entry, {r.name: r.passed for r in results}, code


@pytest.mark.parametrize("name", ["FIX-0001-tests.md", "FIX-0002-tests.md"])
def test_fixture_rows_match_the_recorded_outcomes(tmp_path, name):
    entry, outcome, code = _run_fixture(tmp_path, name)
    assert outcome == entry["outcome"]
    assert code == entry["exit"]


def test_a_planted_outcome_is_reported(tmp_path):
    """The red control of the outcome leg: one flipped recorded row differs."""
    entry, outcome, _ = _run_fixture(tmp_path, "FIX-0001-tests.md")
    planted = dict(entry["outcome"], green_echo=not entry["outcome"]["green_echo"])
    assert outcome != planted
    assert {n for n in outcome if outcome[n] != planted[n]} == {"green_echo"}

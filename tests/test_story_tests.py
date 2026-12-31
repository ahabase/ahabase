"""The story test runner's suite (AHA-0041 R1, R2).

Every surface name and behavior of the engine on scratch tests files
inside a scratch ``_grid4d`` tree: the parse and its per-row problems,
the definition errors and the pipeline lint, the nine judges, both
frames, the timeout and its shape, the cwd anchor, the variable
expansion, the caller's refusal and extra expect keys, the template
row, ``--dry-run`` and ``--only``, the Execution table flip, the
``Run at`` stamp and its freshness, and the door. A row that must not
run writes a marker file, so "not run" is measured, never assumed.
The mutant suite (test_story_tests_mutants.py) turns each of these red.

Capability: story-test-runner
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
from click.testing import CliRunner

from ahabase import story_tests
from ahabase.cli_story import story_group
from ahabase.story_tests import expectations

posix_only = pytest.mark.skipif(sys.platform == "win32", reason="the frames are POSIX shells")

TABLE_HEADER = "| Test | Result | Date |\n|------|--------|------|\n"


def _tests_file(root: Path, yaml_body: str, rows: tuple[str, ...] = (),
                name: str = "DEMO-0001-tests.md") -> Path:
    """A tests file under ``<root>/_grid4d/story/`` with an Execution table."""
    story = root / "_grid4d" / "story"
    story.mkdir(parents=True, exist_ok=True)
    table = TABLE_HEADER + "".join(f"| {r} | ⚪ | |\n" for r in rows)
    path = story / name
    path.write_text(f"# DEMO-0001-tests\n\n## Definition\n\n```yaml\n{yaml_body}```\n\n"
                    f"## Execution\n\n{table}\n## Related\n\n- none\n", encoding="utf-8")
    return path


def _run(path: Path, **kwargs):
    results, code = story_tests.run_tests_from_file(path, **kwargs)
    return {r.name: r for r in results}, code


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(cwd), *args], check=True,
                          capture_output=True, text=True, encoding="utf-8").stdout.strip()


def _repo(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    _git(root, "init", "-q")
    _git(root, "config", "user.name", "Fixture")
    _git(root, "config", "user.email", "fixture@example.invalid")
    return root


# --- the surface -------------------------------------------------------------

def test_surface_names():
    for name in ("TestSpec", "TestResult", "parse_tests", "extract_yaml_block",
                 "definition_error", "pipeline_warnings", "run_tests_from_file",
                 "update_execution_table", "head_sha", "stamp_run_at", "tests_freshness"):
        assert callable(getattr(story_tests, name)), name


def test_run_signature_is_the_frozen_contract():
    import inspect
    params = inspect.signature(story_tests.run_tests_from_file).parameters
    assert list(params) == ["file_path", "dry_run", "only", "variables", "refuse",
                            "extra_expect_keys"]
    assert all(params[p].kind is inspect.Parameter.KEYWORD_ONLY for p in list(params)[1:])
    assert [params[p].default for p in list(params)[1:]] == [False, None, None, None, ()]


# --- parse, problems, definition ---------------------------------------------

def test_parse_rows_fields_and_pipefail():
    rows = story_tests.parse_tests("pipefail: true\ntests:\n  - name: a\n    description: d\n"
                                   "    command: echo a\n    expect:\n      exit_code: 0\n"
                                   "  - name: b\n    command: echo b\n")
    assert [(r.name, r.description, r.command, r.expect, r.problems, r.pipefail)
            for r in rows] == [("a", "d", "echo a", {"exit_code": 0}, (), True),
                               ("b", "", "echo b", {}, (), True)]
    assert story_tests.parse_tests("other: 1\n") == []
    assert story_tests.parse_tests("tests:\n  - name: a\n    command: x\n")[0].pipefail is False


@posix_only
def test_problems_unknown_row_key(tmp_path):
    marker = tmp_path / "ran"
    path = _tests_file(tmp_path, f"tests:\n  - name: a\n    command: touch {marker}\n"
                                 f"    expected: 1\n")
    results, code = _run(path)
    assert code == 1 and not results["a"].passed and not marker.exists()
    assert "unknown row key(s): expected" in results["a"].message
    assert results["a"].message.endswith("(not run)")


@posix_only
def test_problems_empty_expect(tmp_path):
    marker = tmp_path / "ran"
    path = _tests_file(tmp_path, f"tests:\n  - name: a\n    command: touch {marker}\n"
                                 f"    expect: {{}}\n  - name: b\n    command: touch {marker}\n"
                                 f"    expect:\n")
    results, code = _run(path)
    assert code == 1 and not marker.exists()
    for name in ("a", "b"):
        assert "expect: is empty" in results[name].message


def test_definition_errors():
    def doc(body):
        return f"## Definition\n\n```yaml\n{body}```\n"
    err = story_tests.definition_error
    assert err("no block") == "no ```yaml block under ## Definition"
    assert "(file line 7, column 1)" in err("x\n## Definition\n\n```yaml\ntests:\n  - name: [\n```\n")
    assert err(doc("tests: []\n")) == "YAML loads but has no non-empty `tests:` list"
    assert err(doc("tests: [1]\n")).startswith("`tests:` must be a list of mappings")
    assert err(doc("tests:\n  - name: a\n")) == "test a has no `command` string"
    assert err(doc("tests:\n  - command: x\n")) == "test #1 has no `name` string"
    assert err(doc("tests:\n  - {name: a, command: x}\n  - {name: a, command: y}\n")) \
        == "test name a is used twice"
    assert err(doc("tests:\n  - {name: a, command: x}\n")) is None
    assert story_tests.extract_yaml_block(doc("tests: 1\n")) == "tests: 1\n"


def test_door_reports_an_unparseable_definition(tmp_path, capsys):
    path = _tests_file(tmp_path, "tests:\n  - name: a\n    command: x\n  - name: a\n    command: y\n")
    assert _run(path) == ({}, 1)
    assert "tests definition does not parse - test name a is used twice" in capsys.readouterr().out


def test_pipeline_warnings():
    def doc(body):
        return f"## Definition\n\n```yaml\n{body}```\n"
    assert len(story_tests.pipeline_warnings(doc("tests:\n  - {name: a, command: 'x | y'}\n"))) == 1
    assert story_tests.pipeline_warnings(doc("tests:\n  - {name: a, command: \"echo 'a|b'\"}\n")) == []
    assert story_tests.pipeline_warnings(doc("tests:\n  - {name: a, command: 'x || y'}\n")) == []
    assert story_tests.pipeline_warnings(
        doc("pipefail: true\ntests:\n  - {name: a, command: 'x | y'}\n")) == []


# --- the judges --------------------------------------------------------------

JUDGE_ROWS = {
    # name: (command, expect yaml, passes)
    "exit_default_green": ("true", "", True),
    "exit_default_red": ("exit 1", "", False),
    "exit_explicit": ("exit 3", "exit_code: 3", True),
    "exit_explicit_red": ("exit 0", "exit_code: 3", False),
    "stdout_in": ("echo hello", "stdout_contains: ell", True),
    "stdout_in_red": ("echo hello", "stdout_contains: bye", False),
    "stdout_out": ("echo hello", "stdout_not_contains: bye", True),
    "stdout_out_red": ("echo hello", "stdout_not_contains: ell", False),
    "stderr_in": ("echo oops >&2", "stderr_contains: oop", True),
    "stderr_in_red": ("echo oops >&2", "stderr_contains: zzz", False),
    "stderr_out": ("echo oops >&2", "stderr_not_contains: zzz", True),
    "stderr_out_red": ("echo oops >&2", "stderr_not_contains: oop", False),
    "file_exists_green": ("true", "file_exists: '{wiki}/story'", True),
    "file_exists_red": ("true", "file_exists: '{wiki}/nope'", False),
    "file_contains_green": ("true", "file_contains: {path: '{wiki}/story/data.txt', content: needle}",
                            True),
    "file_contains_red": ("true", "file_contains: {path: '{wiki}/story/data.txt', content: hay}",
                          False),
}


def _judge_results(tmp_path):
    body = "tests:\n" + "".join(
        f"  - name: {name}\n    command: \"{cmd}\"\n" + (f"    expect:\n      {exp}\n" if exp else "")
        for name, (cmd, exp, _) in JUDGE_ROWS.items())
    path = _tests_file(tmp_path, body)
    (path.parent / "data.txt").write_text("a needle in it", encoding="utf-8")
    return _run(path)[0]


@posix_only
@pytest.mark.parametrize("judge", ["exit", "stdout_in", "stdout_out", "stderr_in", "stderr_out",
                                   "file_exists", "file_contains"])
def test_judge(tmp_path, judge):
    results = _judge_results(tmp_path)
    for name, (_, _, passes) in JUDGE_ROWS.items():
        if name.startswith(judge):
            assert results[name].passed is passes, (name, results[name].message)


@posix_only
def test_judge_messages_are_the_pinned_formats(tmp_path):
    results = _judge_results(tmp_path)
    assert results["exit_default_red"].message.startswith("exit_code: expected 0, got 1")
    assert results["stdout_in_red"].message.startswith("stdout_contains: 'bye' not found")
    assert results["stdout_out_red"].message.startswith("stdout_not_contains: 'ell' was found")
    assert results["stderr_in_red"].message.startswith("stderr_contains: 'zzz' not found")
    assert results["stderr_out_red"].message.startswith("stderr_not_contains: 'oop' was found")
    assert results["file_exists_red"].message.startswith("file_exists: '")
    assert "file_contains: 'hay' not in" in results["file_contains_red"].message
    assert "--- captured output ---" in results["stdout_in_red"].message


@posix_only
def test_judge_value_shapes(tmp_path):
    marker = tmp_path / "ran"
    path = _tests_file(tmp_path, f"tests:\n  - name: a\n    command: touch {marker}\n"
                                 f"    expect:\n      stdout_contains: [x, y]\n"
                                 f"      file_exists: 3\n      file_contains: oops\n")
    message = _run(path)[0]["a"].message
    assert not marker.exists()
    assert "stdout_contains: expected a single string, got list" in message
    assert "file_exists: expected a string path, got int" in message
    assert "file_contains: expected a mapping of path and content, got str" in message


@posix_only
def test_judge_unknown_expect_key(tmp_path):
    marker = tmp_path / "ran"
    body = f"tests:\n  - name: a\n    command: touch {marker}\n    expect:\n      output_contains: x\n"
    results = _run(_tests_file(tmp_path, body))[0]
    assert not results["a"].passed and not marker.exists()
    assert "unknown expect key(s): output_contains" in results["a"].message
    # the caller's own key widens the set
    results = _run(_tests_file(tmp_path, body), extra_expect_keys=("output_contains",))[0]
    assert results["a"].passed and marker.exists()


def test_known_expect_keys():
    assert expectations.KNOWN_EXPECT_KEYS == {
        "exit_code", "stdout_contains", "stdout_not_contains", "stderr_contains",
        "stderr_not_contains", "file_exists", "file_contains", "timeout", "cwd"}


@posix_only
def test_exit_127_hint(tmp_path):
    path = _tests_file(tmp_path, "tests:\n  - name: a\n    command: no-such-command-aha41\n")
    assert "exit 127: interpreter or command not found" in _run(path)[0]["a"].message


def test_failure_detail_keeps_head_and_tail():
    from ahabase.story_tests.context import failure_detail
    out = "\n".join(f"l{i}" for i in range(20))
    detail = failure_detail(subprocess.CompletedProcess([], 1, out, ""))
    assert "l0" in detail and "l1" in detail and "l19" in detail and "(13 lines omitted)" in detail
    assert failure_detail(subprocess.CompletedProcess([], 1, "", "")) == ""


# --- the frames, the timeout, the cwd ----------------------------------------

@posix_only
def test_frame_default_is_sh(tmp_path):
    body = ("tests:\n  - name: a\n    command: 'echo \"frame=$0\"'\n"
            "  - name: fail_closed\n    command: \"false\\necho marker\"\n"
            "  - name: pipe\n    command: false | true\n")
    results = _run(_tests_file(tmp_path, body))[0]
    assert "frame=/bin/sh" in results["a"].stdout
    assert not results["fail_closed"].passed          # set -e: a red leg is not masked
    assert results["pipe"].passed                     # no pipefail: the last stage decides
    sh_is_bash = "BASH" in subprocess.run(["/bin/sh", "-c", "echo ${BASH_VERSION:+BASH}"],
                                          capture_output=True, text=True, encoding="utf-8").stdout
    if not sh_is_bash:                                # the $BASH_VERSION probe where it can tell
        probe = _tests_file(tmp_path, "tests:\n  - name: b\n    command: 'test -z \"$BASH_VERSION\"'\n")
        assert _run(probe)[0]["b"].passed


@posix_only
def test_frame_pipefail(tmp_path):
    body = ("pipefail: true\ntests:\n  - name: a\n    command: 'echo \"frame=$0 v=$BASH_VERSION\"'\n"
            "  - name: pipe\n    command: false | true\n"
            "  - name: probe\n    command: set -o | grep -E '^pipefail[[:space:]]+on'\n")
    results = _run(_tests_file(tmp_path, body))[0]
    assert "frame=/bin/bash v=" in results["a"].stdout and "v=\n" not in results["a"].stdout
    assert not results["pipe"].passed
    assert results["probe"].passed, results["probe"].message


@posix_only
def test_timeout_fires_and_its_shape(tmp_path):
    marker = tmp_path / "ran"
    body = ("tests:\n  - name: slow\n    command: sleep 5\n    expect:\n      timeout: 1\n"
            f"  - name: shape\n    command: touch {marker}\n    expect:\n      timeout: soon\n"
            "  - name: fast\n    command: sleep 1\n    expect:\n      timeout: 4\n")
    results = _run(_tests_file(tmp_path, body))[0]
    assert results["slow"].message.startswith("Timeout after 1s (elapsed ")
    assert results["shape"].message == "timeout: expected a number of seconds, got str ('soon')"
    assert not marker.exists()
    assert results["fast"].passed


@posix_only
def test_cwd_anchor(tmp_path, monkeypatch):
    tree = tmp_path / "tree"
    (tree / "sub").mkdir(parents=True)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    body = ("tests:\n  - name: root\n    command: pwd -P\n"
            "  - name: rel\n    command: pwd -P\n    expect:\n      cwd: sub\n"
            f"  - name: abs\n    command: pwd -P\n    expect:\n      cwd: '{elsewhere}'\n")
    results = _run(_tests_file(tree, body))[0]
    assert results["root"].stdout.strip() == str(tree.resolve())
    assert results["rel"].stdout.strip() == str((tree / "sub").resolve())
    assert results["abs"].stdout.strip() == str(elsewhere.resolve())


# --- variables, refuse, template ---------------------------------------------

@posix_only
def test_variable_expansion(tmp_path, monkeypatch):
    monkeypatch.setenv("AHABASE_WORKSPACE", str(tmp_path / "ws"))
    body = ("tests:\n  - name: a\n    command: \"echo w={workspace} g={wiki} c={cli} u={nope} "
            "h=${HOME:+set}; echo x | awk '{print}'\"\n")
    path = _tests_file(tmp_path, body)
    out = _run(path, variables={"{cli}": "/opt/tool"})[0]["a"].stdout
    assert f"w={tmp_path / 'ws'} g={path.parent.parent} c=/opt/tool u={{nope}} h=set\nx\n" == out
    # the caller may override the engine's own two
    out = _run(path, variables={"{wiki}": "W"})[0]["a"].stdout
    assert " g=W " in out and " c={cli} " in out


@posix_only
def test_refuse_sees_the_expanded_command_before_the_frame(tmp_path):
    marker = tmp_path / "ran"
    seen = []

    def refuse(command, spec):
        seen.append((command, spec.name))
        return "refused: by the caller" if "danger" in command else None

    body = (f"tests:\n  - name: bad\n    command: '{{x}} danger; touch {marker}'\n"
            f"  - name: ok\n    command: echo fine\n")
    results, code = _run(_tests_file(tmp_path, body), variables={"{x}": "echo"}, refuse=refuse)
    assert seen == [(f"echo danger; touch {marker}", "bad"), ("echo fine", "ok")]
    assert results["bad"].message == "refused: by the caller" and not marker.exists()
    assert results["ok"].passed and code == 1


@posix_only
def test_template_row_refused(tmp_path):
    marker = tmp_path / "ran"
    body = f"tests:\n  - name: R1_placeholder\n    command: touch {marker}\n"
    results, code = _run(_tests_file(tmp_path, body))
    assert code == 1 and not marker.exists()
    assert results["R1_placeholder"].message.startswith("unfilled template test")


# --- dry run, only, the table, the stamp -------------------------------------

@posix_only
def test_dry_run_executes_nothing(tmp_path, capsys):
    marker = tmp_path / "ran"
    path = _tests_file(tmp_path, f"tests:\n  - name: a\n    description: the a\n"
                                 f"    command: touch {marker}\n", rows=("a",))
    before = path.read_bytes()
    assert _run(path, dry_run=True) == ({}, 0)
    assert not marker.exists() and path.read_bytes() == before
    assert "Found 1 tests\n  - a: the a" in capsys.readouterr().out


@posix_only
def test_only_runs_the_named_rows(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    path = _tests_file(tmp_path, f"tests:\n  - name: a\n    command: touch {a}\n"
                                 f"  - name: b\n    command: touch {b}\n", rows=("a", "b"))
    results, code = _run(path, only=["b"])
    assert list(results) == ["b"] and b.exists() and not a.exists() and code == 0
    assert "| a | ⚪ |" in path.read_text(encoding="utf-8")


@posix_only
def test_table_flip(tmp_path):
    path = _tests_file(tmp_path, "tests:\n  - name: green\n    command: 'true'\n"
                                 "  - name: red\n    command: 'false'\n"
                                 "  - name: added\n    command: 'true'\n", rows=("green", "red"))
    _run(path)
    text = path.read_text(encoding="utf-8")
    assert "| green | ✅ |" in text and "| red | ❌ |" in text and "| added | ✅ |" in text
    assert text.index("| red |") < text.index("| added |") < text.index("## Related")
    before = path.read_bytes()
    _run(path)                                   # same results, no git: nothing to write
    assert path.read_bytes() == before


@posix_only
def test_stamp_names_the_head_the_run_saw(tmp_path):
    repo = _repo(tmp_path / "repo")
    path = _tests_file(repo, "tests:\n  - name: a\n    command: 'true'\n", rows=("a",))
    (repo / "code.py").write_text("x = 1\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "content")
    content_commit = _git(repo, "rev-parse", "HEAD")
    _run(path)
    assert f"Run at {content_commit}\n" in path.read_text(encoding="utf-8")
    _git(repo, "commit", "-qam", "stamp")
    assert _git(repo, "rev-parse", "HEAD~1") == content_commit   # the stamp names its parent
    assert story_tests.tests_freshness(path, "DEMO-0001") == ("fresh", content_commit[:8])


@posix_only
def test_restamp_keeps_the_blank_line_after_the_stamp():
    from ahabase.story_tests.table import stamp_run_at
    content = "## Execution\n\n| a |\n\nRun at aaaaaaa\n\n## Related\n"
    assert stamp_run_at(content, "bbbbbbb") == content.replace("aaaaaaa", "bbbbbbb")


def test_stale_stamp_is_seen(tmp_path):
    repo = _repo(tmp_path / "repo")
    path = _tests_file(repo, "tests:\n  - name: a\n    command: 'true'\n", rows=("a",))
    (repo / "code.py").write_text("x = 1\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "content")
    _run(path)
    _git(repo, "commit", "-qam", "stamp")
    (repo / "code.py").write_text("x = 2\n", encoding="utf-8")                       # a tracked edit
    assert story_tests.tests_freshness(path, "DEMO-0001")[0] == "stale"
    _git(repo, "checkout", "-q", "code.py")
    (repo / "new.py").write_text("", encoding="utf-8")                               # an untracked file
    state, detail = story_tests.tests_freshness(path, "DEMO-0001")
    assert state == "stale" and detail.endswith("new.py")
    (repo / "new.py").unlink()
    (path.parent / "DEMO-0001.md").write_text("own", encoding="utf-8")               # the story's own doc
    assert story_tests.tests_freshness(path, "DEMO-0001")[0] == "fresh"
    assert story_tests.tests_freshness(repo / "code.py", "DEMO-0001") == ("unknown", "no Run at line")


def test_stamp_run_at_writes_and_replaces():
    doc = "## Execution\n\n| a | ✅ |\n\n## Related\n"
    once = story_tests.stamp_run_at(doc, "a" * 40)
    assert once == f"## Execution\n\n| a | ✅ |\n\nRun at {'a' * 40}\n\n## Related\n"
    assert story_tests.stamp_run_at(once, "b" * 40).count("Run at ") == 1
    assert story_tests.stamp_run_at(doc, None) == doc


# --- the door ----------------------------------------------------------------

@posix_only
def test_door(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    path = _tests_file(tmp_path, f"tests:\n  - name: a\n    command: touch {a}\n"
                                 f"  - name: b\n    command: 'touch {b}; false'\n", rows=("a", "b"))
    runner = CliRunner()
    dry = runner.invoke(story_group, ["test", str(path), "--dry-run"])
    assert dry.exit_code == 0 and "Found 2 tests" in dry.output and not a.exists()
    only = runner.invoke(story_group, ["test", str(path), "--only", "a"])
    assert only.exit_code == 0 and "a: PASS" in only.output and "1/1 passed" in only.output
    full = runner.invoke(story_group, ["test", str(path)])
    assert full.exit_code == 1 and "b: FAIL" in full.output and "1/2 passed" in full.output


# --- the custody boundary ----------------------------------------------------

def test_custody_boundary_in_the_source():
    """The base carries no live-channel guard of a consumer: no send list, no
    collab command literal, no ``allow_live_send`` among the known keys."""
    import re
    import ahabase
    package = Path(ahabase.__file__).parent
    forbidden = re.compile(r"collab\s+(chat|task)|allow_live_send|live_send", re.IGNORECASE)
    hits = [f"{p.relative_to(package)}:{i}" for p in sorted(package.rglob("*.py"))
            for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
            if forbidden.search(line)]
    assert hits == []
    assert not any("live" in k for k in expectations.KNOWN_EXPECT_KEYS)

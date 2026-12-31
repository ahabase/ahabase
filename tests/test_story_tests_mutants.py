"""The story test runner's mutants (AHA-0041 R1): every guarantee has a red control.

Each mutant edits ONE span of a copy of the package source (the span must
occur exactly once, so a drifted mutant fails loudly instead of testing
nothing) and runs the named tests of test_story_tests.py against the copy
in a child interpreter; the mutant is killed when the child is red. The
unmutated copy runs the same selection green first (the positive control),
and the child proves it imported the copy, not the installed package.

Capability: story-test-runner
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import ahabase

PACKAGE = Path(ahabase.__file__).parent
SUITE = Path(__file__).parent / "test_story_tests.py"
PARITY = Path(__file__).parent / "test_story_tests_parity.py"

# (id, module, span, replacement, -k selection[, suite])
MUTANTS = [
    # the judges, each disabled
    ("judge-exit-code", "expectations.py", "    _check_exit_code,\n", "", "test_judge and exit"),
    ("judge-stdout-contains", "expectations.py", '    _check_text("stdout_contains", "stdout", True),\n',
     "", "test_judge and stdout_in"),
    ("judge-stdout-not-contains", "expectations.py",
     '    _check_text("stdout_not_contains", "stdout", False),\n', "", "test_judge and stdout_out"),
    ("judge-stderr-contains", "expectations.py", '    _check_text("stderr_contains", "stderr", True),\n',
     "", "test_judge and stderr_in"),
    ("judge-stderr-not-contains", "expectations.py",
     '    _check_text("stderr_not_contains", "stderr", False),\n', "", "test_judge and stderr_out"),
    ("judge-file-exists", "expectations.py", "    _check_file_exists,\n", "", "test_judge and file_exists"),
    ("judge-file-contains", "expectations.py", "    _check_file_contains,\n", "",
     "test_judge and file_contains"),
    ("judge-value-shapes", "expectations.py", "    out += _check_value_shapes(spec, None, ctx)\n", "",
     "test_judge_value_shapes"),
    ("unknown-expect-key-ignored", "expectations.py", "if k not in ctx.known", "if False",
     "test_judge_unknown_expect_key"),
    ("extra-expect-keys-dropped", "expectations.py",
     "KNOWN_EXPECT_KEYS | frozenset(extra_expect_keys)", "KNOWN_EXPECT_KEYS",
     "test_judge_unknown_expect_key"),
    # the frames
    ("default-frame-bash", "command.py", 'return "set -e\\n" + command, None',
     'return "set -e\\n" + command, "/bin/bash"', "test_frame_default_is_sh"),
    ("default-frame-no-set-e", "command.py", 'return "set -e\\n" + command, None',
     'return command, None', "test_frame_default_is_sh"),
    ("pipefail-frame-dropped", "command.py", '"set -eo pipefail\\n" + command',
     '"set -e\\n" + command', "test_frame_pipefail"),
    ("pipefail-opt-in-ignored", "spec.py", 'pipefail = data.get("pipefail") is True',
     "pipefail = False", "test_frame_pipefail or test_parse_rows"),
    # the timeout
    ("timeout-not-applied", "engine.py", "text=True, timeout=timeout, cwd=cwd, encoding=\"utf-8\")",
     "text=True, timeout=None, cwd=cwd, encoding=\"utf-8\")", "test_timeout"),
    ("timeout-shape-unchecked", "engine.py", "timeout = int(raw_timeout or 60)", "timeout = 60",
     "test_timeout"),
    # the cwd anchor
    ("cwd-anchor-dropped", "context.py", "        return None\n    return root\n",
     "        return None\n    return None\n", "test_cwd_anchor"),
    ("cwd-override-ignored", "context.py", "return (root / p).resolve()", "return root",
     "test_cwd_anchor"),
    # the table flip and the stamp
    ("table-cell-not-flipped", "table.py", "if current_status != new_status:", "if False:",
     "test_table_flip"),
    ("table-cell-inverted", "table.py", '"✅" if result_map[test_name].passed else "❌"',
     '"❌" if result_map[test_name].passed else "✅"', "test_table_flip"),
    ("table-missing-row-not-added", "table.py", "    if missing:\n", "    if False:\n",
     "test_table_flip"),
    ("stamp-names-another-commit", "table.py", '"rev-parse", "HEAD"]', '"rev-parse", "HEAD~1"]',
     "test_stamp_names"),
    ("freshness-blind-to-changes", "table.py",
     "outside = [p for p in diff + untracked if not is_own(p)]", "outside = []",
     "test_stale_stamp"),
    ("freshness-blind-to-untracked", "table.py", "for p in diff + untracked if", "for p in diff if",
     "test_stale_stamp"),
    # the caller's refusal
    ("refuse-not-called", "engine.py", "    if refuse is not None:\n", "    if False:\n",
     "test_refuse"),
    ("refuse-sees-the-frame", "engine.py", "refusal = refuse(command, spec)",
     'refusal = refuse("set -e\\n" + command, spec)', "test_refuse"),
    ("refuse-before-expansion", "engine.py", "refusal = refuse(command, spec)",
     "refusal = refuse(spec.command, spec)", "test_refuse"),
    # the template row, the per-row problems, the definition
    ("template-row-runs", "engine.py", "if spec.name == TEMPLATE_ROW:", "if False:",
     "test_template_row"),
    ("unknown-row-key-dropped", "spec.py", "        if unknown:\n", "        if False:\n",
     "test_problems_unknown_row_key"),
    ("empty-expect-accepted", "spec.py", 'if "expect" in test and not expect:', "if False:",
     "test_problems_empty_expect"),
    ("problems-not-failing", "expectations.py", "out = list(spec.problems or ())", "out = []",
     "test_problems"),
    ("duplicate-names-accepted", "definition.py", 'if test["name"] in seen:', "if False:",
     "test_definition_errors or test_door_reports"),
    # the variables
    ("variable-wiki-left-literal", "command.py", '"{wiki}": wiki_path.as_posix()', '"{wik}": wiki_path.as_posix()',
     "test_variable_expansion"),
    ("caller-variables-dropped", "command.py", "values.update(variables or {})", "pass",
     "test_variable_expansion"),
    ("variable-workspace-wrong", "command.py", '"{workspace}": get_workspace_dir().as_posix()',
     '"{workspace}": get_workspace_dir().parent.as_posix()', "test_variable_expansion"),
    # dry run, only
    ("dry-run-executes", "engine.py", "    if dry_run:\n", "    if False:\n", "test_dry_run"),
    ("only-ignored", "engine.py", "tests = [t for t in tests if t.name in only]", "tests = tests",
     "test_only"),
    # the custody boundary: a consumer's guard planted in the base
    ("custody-key-in-base", "expectations.py", '"file_contains", "timeout", "cwd",',
     '"file_contains", "timeout", "cwd", "allow_' + 'live_send",', "test_custody"),
    ("custody-send-list-in-base", "engine.py", 'TEMPLATE_ROW = "R1_placeholder"',
     'TEMPLATE_ROW = "R1_placeholder"\nSENDS = ("collab' + ' chat send",)', "test_custody"),
    # the recorded reference (R3, the cold leg): a drift from the proven runner is red
    ("parity-frame-drift", "command.py", 'return "set -e\\n" + command, None',
     'return "set -e \\n" + command, None', "test_base_matches_the_recorded_reference", PARITY),
    ("parity-lint-drift", "definition.py", "def pipeline_warnings(content: str) -> list[str]:",
     "def pipeline_warnings(content: str) -> list[str]:\n    return []\n\n\ndef _unused(content):",
     "test_base_matches_the_recorded_reference", PARITY),
    ("parity-outcome-drift", "expectations.py", "    _check_file_exists,\n", "",
     "test_fixture_rows_match", PARITY),
    ("parity-text-judge-drift", "expectations.py",
     '    _check_text("stderr_not_contains", "stderr", False),\n', "", "test_fixture_rows_match", PARITY),
]


def _copy(tmp_path: Path) -> Path:
    src = tmp_path / "src"
    shutil.copytree(PACKAGE, src / "ahabase", ignore=shutil.ignore_patterns("__pycache__"))
    return src


def _child(src: Path, selection: str, suite: Path = SUITE) -> subprocess.CompletedProcess:
    env = {**os.environ, "PYTHONPATH": str(src), "PYTHONDONTWRITEBYTECODE": "1"}
    probe = subprocess.run([sys.executable, "-c", "import ahabase; print(ahabase.__file__)"],
                           env=env, capture_output=True, text=True, encoding="utf-8")
    assert probe.stdout.strip() == str(src / "ahabase" / "__init__.py"), probe
    return subprocess.run([sys.executable, "-m", "pytest", str(suite), "-q", "-x",
                           "-p", "no:cacheprovider", "-k", selection],
                          env=env, capture_output=True, text=True, timeout=300, encoding="utf-8")


@pytest.mark.skipif(sys.platform == "win32", reason="the frames are POSIX shells")
@pytest.mark.parametrize("mutant", MUTANTS, ids=[m[0] for m in MUTANTS])
def test_mutant_is_killed(tmp_path, mutant):
    _, module, span, replacement, selection, *suite = mutant
    src = _copy(tmp_path)
    green = _child(src, selection, *suite)
    assert green.returncode == 0, f"positive control red:\n{green.stdout[-2000:]}"
    target = src / "ahabase" / "story_tests" / module
    text = target.read_text(encoding="utf-8")
    assert text.count(span) == 1, f"mutant span occurs {text.count(span)} times in {module}"
    target.write_text(text.replace(span, replacement), encoding="utf-8")
    red = _child(src, selection, *suite)
    assert red.returncode == 1, f"mutant survived (rc {red.returncode}):\n{red.stdout[-2000:]}"


@pytest.mark.skipif(sys.platform == "win32", reason="the frames are POSIX shells")
def test_harness_reports_a_surviving_mutant(tmp_path):
    """The harness's own red control: an equivalent mutant (a comment edit) survives."""
    src = _copy(tmp_path)
    target = src / "ahabase" / "story_tests" / "engine.py"
    span = "# the elapsed time separates a slow row from a hung one"
    text = target.read_text(encoding="utf-8")
    assert text.count(span) == 1
    target.write_text(text.replace(span, "# an equivalent edit"), encoding="utf-8")
    assert _child(src, "test_timeout").returncode == 0

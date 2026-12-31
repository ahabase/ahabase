"""Running a tests file: each row prepared, executed in its frame, judged, recorded.

Implements: implementation-story-test-runner-blueprint
Blueprint: implementation-story-test-runner-blueprint

Capability: story-test-runner
"""

from __future__ import annotations

import subprocess
import time
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from typing import Optional

from .command import expand_variables, frame_argv, shell_script
from .context import EXIT_127_HINT, execution_cwd, failure_detail, grid_anchor
from .definition import definition_error, extract_yaml_block, pipeline_warnings
from .expectations import Judging, definition_failures, validate_expectations
from .spec import TestResult, TestSpec, parse_tests
from .table import update_execution_table

#: the name the minted template row carries - an unfilled tests file
TEMPLATE_ROW = "R1_placeholder"

Refuse = Callable[[str, TestSpec], Optional[str]]


def _prepare(spec: TestSpec, ctx: Judging, refuse: Optional[Refuse]):
    """(script, shell, timeout, cwd) for a row, or the TestResult that ends it.

    Capability: story-test-runner

    Everything judged before execution - a broken row never runs, so a
    dead check has no side effect: the definition problems, the
    timeout's shape, then the caller's refusal on the expanded command.
    """
    early = definition_failures(spec, ctx)
    if early:
        return TestResult(name=spec.name, passed=False,
                          message="; ".join(early) + " (not run)")
    command = expand_variables(spec.command, ctx.wiki_path, ctx.variables)
    raw_timeout = spec.expect.get("timeout", 60) if spec.expect else 60
    try:
        timeout = int(raw_timeout or 60)
    except (TypeError, ValueError):
        return TestResult(
            name=spec.name, passed=False,
            message=(f"timeout: expected a number of seconds, got "
                     f"{type(raw_timeout).__name__} ({raw_timeout!r})"))
    if refuse is not None:
        refusal = refuse(command, spec)
        if refusal:
            return TestResult(name=spec.name, passed=False, message=refusal)
    script, shell = shell_script(command, spec.pipefail)
    return script, shell, timeout, execution_cwd(spec, ctx.wiki_path)


def _judge(spec: TestSpec, result, ctx: Judging) -> TestResult:
    """The row's verdict from its finished run.

    Capability: story-test-runner
    """
    failures = validate_expectations(spec, result, ctx)
    if not failures:
        return TestResult(name=spec.name, passed=True, message="OK",
                          exit_code=result.returncode,
                          stdout=result.stdout, stderr=result.stderr)
    # 127: sh itself could not find the command - named only when the
    # row already fails (a row may assert 127)
    if result.returncode == 127:
        failures.append(EXIT_127_HINT)
    message = "; ".join(failures)
    detail = failure_detail(result)
    if detail:
        message = f"{message}\n{detail}"
    return TestResult(name=spec.name, passed=False, message=message,
                      exit_code=result.returncode,
                      stdout=result.stdout, stderr=result.stderr)


def run_test(spec: TestSpec, wiki_path: Optional[Path] = None, *,
             variables: Optional[Mapping[str, str]] = None,
             refuse: Optional[Refuse] = None,
             extra_expect_keys: Iterable[str] = ()) -> TestResult:
    """Execute one row and judge it.

    Capability: story-test-runner

    The command runs in its frame with the cwd anchored to the tests
    file's tree; ``expect.timeout`` cuts it at N seconds (default 60).
    """
    ctx = Judging.of(wiki_path, variables, extra_expect_keys)
    prepared = _prepare(spec, ctx, refuse)
    if isinstance(prepared, TestResult):
        return prepared
    script, shell, timeout, cwd = prepared
    started = time.monotonic()
    try:
        result = subprocess.run(frame_argv(script, shell), capture_output=True,
                                text=True, timeout=timeout, cwd=cwd, encoding="utf-8")
    except subprocess.TimeoutExpired:
        # the elapsed time separates a slow row from a hung one
        elapsed = time.monotonic() - started
        return TestResult(name=spec.name, passed=False,
                          message=f"Timeout after {timeout}s (elapsed {elapsed:.1f}s)")
    except Exception as e:
        return TestResult(name=spec.name, passed=False,
                          message=f"Execution error: {e}")
    return _judge(spec, result, ctx)


def run_tests_from_file(file_path: Path, *, dry_run: bool = False,
                        only: Optional[list[str]] = None,
                        variables: Optional[Mapping[str, str]] = None,
                        refuse: Optional[Refuse] = None,
                        extra_expect_keys: Iterable[str] = ()
                        ) -> tuple[list[TestResult], int]:
    """Run a tests file's rows, print the report, flip the Execution table.

    Capability: story-test-runner

    Returns ``(results, exit_code)``: 0 when every row passed, 1 when any
    failed, the definition does not parse or it holds no rows. A dry run
    lists the rows and executes nothing.
    """
    file_path = Path(file_path)
    content = file_path.read_text(encoding="utf-8")
    error = definition_error(content)
    if error:
        print(f"✗ {file_path.name}: tests definition does not parse - {error}")
        return [], 1
    tests = parse_tests(extract_yaml_block(content))
    if not tests:
        return [], 1
    for warning in pipeline_warnings(content):
        print(f"⚠ lint: {warning}")

    if only:
        tests = [t for t in tests if t.name in only]

    if dry_run:
        print(f"Found {len(tests)} tests")
        for t in tests:
            print(f"  - {t.name}: {t.description}")
        return [], 0

    wiki_path = grid_anchor(file_path)
    results = []
    for spec in tests:
        # the unfilled template row fails here rather than execute - its
        # `echo "TODO"` exits 0 and would let a story complete untested
        if spec.name == TEMPLATE_ROW:
            result = TestResult(
                name=spec.name, passed=False,
                message=f"unfilled template test - replace {TEMPLATE_ROW} with real tests "
                        f"(one per requirement)")
        else:
            result = run_test(spec, wiki_path, variables=variables, refuse=refuse,
                              extra_expect_keys=extra_expect_keys)
        results.append(result)
        print(f"{result.name}: {'PASS' if result.passed else 'FAIL'}")
        if not result.passed:
            print(f"  {result.message}")

    passed = sum(1 for r in results if r.passed)
    print(f"\n{passed}/{len(results)} passed")
    update_execution_table(file_path, results)
    return results, 0 if passed == len(results) else 1

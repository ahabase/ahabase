"""The judges: a row's outcome against its ``expect`` block, one handler per key.

The failure message formats are part of the contract: story documents
and their history pin them.

Implements: implementation-story-test-runner-blueprint
Blueprint: implementation-story-test-runner-blueprint

Capability: story-test-runner
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from .command import expand_variables
from .spec import TestSpec

# The keys a row may carry in its expect block: the seven judged checks
# plus the two control keys the engine reads (timeout - default 60 s;
# cwd - the run directory). Anything else fails the row: a typo would
# pass with every content assertion dead. A caller widens the set with
# its own keys (``extra_expect_keys``).
KNOWN_EXPECT_KEYS = frozenset({
    "exit_code", "stdout_contains", "stdout_not_contains",
    "stderr_contains", "stderr_not_contains", "file_exists",
    "file_contains", "timeout", "cwd",
})

_TEXT_KEYS = ("stdout_contains", "stdout_not_contains",
              "stderr_contains", "stderr_not_contains")


@dataclass
class Judging:
    """What a judge reads beside the row: the anchor, the variables, the known keys."""
    wiki_path: Optional[Path] = None
    variables: Optional[Mapping[str, str]] = None
    known: frozenset = field(default=KNOWN_EXPECT_KEYS)

    @classmethod
    def of(cls, wiki_path: Optional[Path], variables: Optional[Mapping[str, str]],
           extra_expect_keys: Iterable[str] = ()) -> "Judging":
        return cls(wiki_path, variables, KNOWN_EXPECT_KEYS | frozenset(extra_expect_keys))


def _expect(spec: TestSpec) -> dict:
    return spec.expect or {}


def _check_unknown_keys(spec, result, ctx: Judging) -> list[str]:
    """unknown expect key - the row fails naming the key it mistyped."""
    unknown = sorted(k for k in _expect(spec) if k not in ctx.known)
    if not unknown:
        return []
    return [f"unknown expect key(s): {', '.join(unknown)} "
            f"(supported: {', '.join(sorted(ctx.known))})"]


def _check_value_shapes(spec, result, ctx: Judging) -> list[str]:
    """wrongly shaped expect value - the row fails naming key and type.

    The ``*_contains`` keys take a single string (pin more substrings
    inside the command), ``file_exists`` a string path, ``file_contains``
    a mapping of path and content; ``timeout`` is guarded where it is
    consumed, before execution.
    """
    out = []
    for key in _TEXT_KEYS:
        value = _expect(spec).get(key)
        if value is not None and not isinstance(value, str):
            out.append(f"{key}: expected a single string, got "
                       f"{type(value).__name__} (pin more substrings "
                       f"inside the command, or one row per substring)")
    value = _expect(spec).get("file_exists")
    if value is not None and not isinstance(value, str):
        out.append(f"file_exists: expected a string path, got "
                   f"{type(value).__name__}")
    value = _expect(spec).get("file_contains")
    if value is not None and not isinstance(value, dict):
        out.append(f"file_contains: expected a mapping of path and "
                   f"content, got {type(value).__name__}")
    return out


def _check_exit_code(spec, result, ctx: Judging) -> list[str]:
    """exit_code - default expectation 0, with or without a block."""
    expected = _expect(spec).get("exit_code", 0)
    if result.returncode != expected:
        return [f"exit_code: expected {expected}, got {result.returncode}"]
    return []


def _check_text(key: str, stream: str, present: bool):
    def check(spec, result, ctx: Judging) -> list[str]:
        value = _expect(spec).get(key)
        # a non-string value is _check_value_shapes' failure to report
        if not isinstance(value, str):
            return []
        found = value in getattr(result, stream)
        if present and not found:
            return [f"{key}: '{value}' not found"]
        if not present and found:
            return [f"{key}: '{value}' was found"]
        return []
    check.__name__ = f"_check_{key}"
    check.__doc__ = f"{key} - a substring that must{'' if present else ' not'} appear."
    return check


def _check_file_exists(spec, result, ctx: Judging) -> list[str]:
    """file_exists - a path (variables expanded) that must exist."""
    raw = _expect(spec).get("file_exists")
    if not isinstance(raw, str):
        return []
    file_path = expand_variables(raw, ctx.wiki_path, ctx.variables)
    if not Path(file_path).exists():
        return [f"file_exists: '{file_path}' not found"]
    return []


def _check_file_contains(spec, result, ctx: Judging) -> list[str]:
    """file_contains - a path plus content that must appear in it."""
    fc = _expect(spec).get("file_contains")
    if not isinstance(fc, dict):
        return []
    file_path = expand_variables(fc.get("path", ""), ctx.wiki_path, ctx.variables)
    content_expected = fc.get("content", "")
    try:
        file_content = Path(file_path).read_text(encoding="utf-8")
    except Exception as e:
        return [f"file_contains: cannot read {file_path}: {e}"]
    if content_expected not in file_content:
        return [f"file_contains: '{content_expected}' not in {file_path}"]
    return []


CHECKS = [
    _check_unknown_keys,
    _check_value_shapes,
    _check_exit_code,
    _check_text("stdout_contains", "stdout", True),
    _check_text("stdout_not_contains", "stdout", False),
    _check_text("stderr_contains", "stderr", True),
    _check_text("stderr_not_contains", "stderr", False),
    _check_file_exists,
    _check_file_contains,
]


def definition_failures(spec: TestSpec, ctx: Judging) -> list[str]:
    """What is wrong with a row before it runs - checked BEFORE execution.

    Capability: story-test-runner

    A broken row never runs, so a dead check has no side effect: the
    parse problems, an unknown expect key, a wrongly shaped value.
    """
    out = list(spec.problems or ())
    out += _check_unknown_keys(spec, None, ctx)
    out += _check_value_shapes(spec, None, ctx)
    return out


def validate_expectations(spec: TestSpec, result, ctx: Judging) -> list[str]:
    """The failure messages of a finished run (empty when the row passes).

    Capability: story-test-runner
    """
    failures = []
    for check in CHECKS:
        failures.extend(check(spec, result, ctx))
    return failures

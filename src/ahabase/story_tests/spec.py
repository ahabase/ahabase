"""A tests row and its outcome: the two types and the parse into them.

Implements: implementation-story-test-runner-blueprint
Blueprint: implementation-story-test-runner-blueprint

Capability: story-test-runner
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import yaml

# The keys a row itself may carry; anything else (`expected:`, a
# row-level `timeout:`) would be dropped with its assertions dead
KNOWN_ROW_KEYS = frozenset({"name", "description", "command", "expect"})


@dataclass
class TestSpec:
    """One row of a tests file.

    ``problems`` - what parse_tests found wrong with the row (unknown
    row keys, an empty expect); the row fails before it runs.
    ``pipefail`` - the tests file opted in: bash with ``set -eo pipefail``.
    """
    __test__ = False  # a type, not a pytest class

    name: str
    description: str
    command: str
    expect: dict
    problems: tuple = ()
    pipefail: bool = False


@dataclass
class TestResult:
    """The outcome of one row."""
    __test__ = False

    name: str
    passed: bool
    message: str
    exit_code: Optional[int] = None
    stdout: Optional[str] = None
    stderr: Optional[str] = None


def parse_tests(yaml_content: str) -> list[TestSpec]:
    """The rows of a Definition yaml block, in file order.

    Capability: story-test-runner
    """
    data = yaml.safe_load(yaml_content)
    if not data or "tests" not in data:
        return []
    # a file opts in to bash + pipefail with a top-level `pipefail: true`
    pipefail = data.get("pipefail") is True
    tests = []
    for test in data["tests"]:
        problems = []
        unknown = sorted(k for k in test if k not in KNOWN_ROW_KEYS)
        if unknown:
            problems.append(f"unknown row key(s): {', '.join(unknown)} "
                            f"(a row carries {', '.join(sorted(KNOWN_ROW_KEYS))}; "
                            f"checks belong under expect:)")
        expect = test.get("expect", {})
        # `expect:` with no value and the literal `expect: {}` alike: a
        # key that asserts nothing
        if "expect" in test and not expect:
            expect = {}
            problems.append("expect: is empty - give exit_code or remove the key")
        tests.append(TestSpec(
            name=test.get("name", "unnamed"),
            description=test.get("description", ""),
            command=test.get("command", ""),
            expect=expect,
            problems=tuple(problems),
            pipefail=pipefail,
        ))
    return tests

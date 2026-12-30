"""The story test runner: a ``-tests.md`` file's yaml rows, run and recorded.

A story's tests file carries its rows under ``## Definition`` (a yaml
block: ``tests:`` - each row a ``name``, a ``description``, a ``command``
and an ``expect`` block - plus an optional top-level ``pipefail: true``)
and their outcomes under ``## Execution`` (a table flipped by the run,
with a ``Run at <head>`` line naming the commit the run saw).

The engine is a migration of a proven runner, not a new invention: the
seam contract (the names below and the signature of
``run_tests_from_file``) is frozen by the graduation dossier, so a
consumer that ran the proven runner reaches this one by import. What
stays the caller's: the values of its own variables (``variables`` maps
``{name}`` to a value), any refusal of its own (``refuse(command, spec)``
sees the expanded command before the frame and returns a message or
``None``) and its own expect keys (``extra_expect_keys``).

Implements: implementation-story-test-runner-blueprint
Blueprint: implementation-story-test-runner-blueprint

Capability: story-test-runner
"""

from __future__ import annotations

from .definition import definition_error, extract_yaml_block, pipeline_warnings
from .engine import run_test, run_tests_from_file
from .spec import TestResult, TestSpec, parse_tests
from .table import head_sha, stamp_run_at, tests_freshness, update_execution_table

__all__ = [
    "TestResult", "TestSpec", "definition_error", "extract_yaml_block", "head_sha",
    "parse_tests", "pipeline_warnings", "run_test", "run_tests_from_file", "stamp_run_at",
    "tests_freshness", "update_execution_table",
]

"""Reading the ``## Definition`` block of a tests file: extract, why it cannot run, the lint.

One answer to "can this definition run?" for every reader - the runner,
the completion gate, a consumer's own hooks.

Implements: implementation-story-test-runner-blueprint
Blueprint: implementation-story-test-runner-blueprint

Capability: story-test-runner
"""

from __future__ import annotations

import re
from typing import Optional

import yaml


def _definition_block(content: str) -> Optional[tuple[str, int]]:
    """The yaml block under ## Definition and its first line's offset in
    the file (0-based), or None.

    Capability: story-test-runner

    The offset comes from the match position - searching the block text
    again would find an earlier identical copy (an example under
    ## Notes) and name its line.
    """
    definition_match = re.search(r"^## Definition\s*$", content, re.MULTILINE)
    if not definition_match:
        return None
    start = definition_match.end()
    yaml_match = re.search(r"```yaml\s*\n(.*?)```", content[start:], re.DOTALL)
    if not yaml_match:
        return None
    return yaml_match.group(1), content[:start + yaml_match.start(1)].count("\n")


def extract_yaml_block(content: str) -> Optional[str]:
    """The yaml block under ## Definition, or None.

    Capability: story-test-runner
    """
    block = _definition_block(content)
    return block[0] if block else None


def definition_error(content: str) -> Optional[str]:
    """Why the ``## Definition`` block of a tests text cannot run, or None
    when it loads into a non-empty ``tests`` list whose entries each carry
    a ``name`` and a ``command`` string, the names unique.

    Capability: story-test-runner

    A YAML error names the line in the FILE (the block offset added), so
    the reader can jump to it.
    """
    block = _definition_block(content)
    if block is None:
        return "no ```yaml block under ## Definition"
    yaml_content, offset = block
    try:
        data = yaml.safe_load(yaml_content)
    except yaml.YAMLError as e:
        mark = getattr(e, "problem_mark", None)
        problem = getattr(e, "problem", None) or str(e).splitlines()[0]
        if mark is None:
            return f"YAML does not load: {problem}"
        return (f"YAML does not load: {problem} "
                f"(file line {offset + mark.line + 1}, column {mark.column + 1})")
    if not isinstance(data, dict) or not data.get("tests"):
        return "YAML loads but has no non-empty `tests:` list"
    if not isinstance(data["tests"], list) or not all(
            isinstance(t, dict) for t in data["tests"]):
        return "`tests:` must be a list of mappings (name, command, expect)"
    # without a command the row would run the frame alone and PASS - a
    # green row that tested nothing; the Execution table is keyed by
    # name, so a duplicate would tally 2/2 over one table row
    seen = set()
    for i, test in enumerate(data["tests"], 1):
        for key in ("name", "command"):
            value = test.get(key)
            if not isinstance(value, str) or not value.strip():
                label = test.get("name") if isinstance(test.get("name"), str) else f"#{i}"
                return f"test {label} has no `{key}` string"
        if test["name"] in seen:
            return f"test name {test['name']} is used twice"
        seen.add(test["name"])
    return None


_QUOTED = re.compile(r"'[^']*'|\"(?:\\.|[^\"\\])*\"")
_PIPE = re.compile(r"(?<![|>])\|(?![|&])")


def pipeline_warnings(content: str) -> list[str]:
    """Rows whose verdict a failing pipeline stage cannot reach (the lint).

    Capability: story-test-runner

    Without ``pipefail: true`` on the file, `set -e` does not see a
    failing stage of `a | b` - only b's exit counts. Each row of such a
    file whose command carries an unquoted pipe is named. Warnings, not
    errors.
    """
    block = _definition_block(content)
    if block is None:
        return []
    try:
        data = yaml.safe_load(block[0])
    except yaml.YAMLError:
        return []
    if not isinstance(data, dict) or data.get("pipefail") is True:
        return []
    out = []
    for test in data.get("tests") or []:
        command = test.get("command") if isinstance(test, dict) else None
        if isinstance(command, str) and _PIPE.search(_QUOTED.sub("", command)):
            out.append(f"test {test.get('name')}: a pipeline without pipefail - a failing "
                       f"first stage is not seen (set `pipefail: true` on the file, or make "
                       f"the row's verdict the last stage's exit)")
    return out

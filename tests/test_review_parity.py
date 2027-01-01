"""The review board against the recorded reference (AHA-0044 R4, the cold leg).

The live parity runs on a development machine, over a whole journal,
where the proven digest is installed (its harness is kept off the public
tree, as for the story test runner). A cold export has neither, so this
suite compares the base board against a recording of the proven digest's
outputs over a synthetic journal (tests/fixtures/review-journal.jsonl,
one story per scenario), in three modes per story: the plain board, the
board with unasked verdict senders, and the board of named seats. The
fixture names the recording's source commit. Each compared dimension has
its red control: a planted difference in that dimension is reported.

Capability: review-board
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from ahabase import review

FIXTURES = Path(__file__).parent / "fixtures"
REFERENCE = json.loads((FIXTURES / "review-reference.json").read_text(encoding="utf-8"))
ROWS = review.load_journal(FIXTURES / "review-journal.jsonl")
DIMS = ("board", "lines", "wait_state")


def _normal(value):
    return json.loads(json.dumps(value, sort_keys=True))


def differences(cases: list[dict]) -> list[tuple[str, str, str]]:
    found = []
    for case in cases:
        board = review.verdict_board(ROWS, case["story"], **case["kwargs"])
        base = {"board": _normal(board), "lines": review.board_lines(board),
                "wait_state": review.wait_state(board)}
        for dim in DIMS:
            if base[dim] != case[dim]:
                found.append((case["story"], case["mode"], dim))
    return found


def test_cold_parity_with_the_recorded_reference():
    cases = REFERENCE["cases"]
    stories = {c["story"] for c in cases}
    assert REFERENCE["source"].startswith("the method's collab digest at ")
    assert len(cases) == 3 * len(stories) and len(stories) >= 13
    assert {c["wait_state"] for c in cases} == {None, "all-answered", "changes"}
    found = differences(cases)
    print(f"cold parity: {len(stories)} stories, {len(ROWS)} rows, {len(cases)} boards, "
          f"{len(found)} differing")
    assert found == []


@pytest.mark.parametrize("dim", DIMS)
def test_a_planted_difference_is_reported(dim):
    cases = copy.deepcopy(REFERENCE["cases"])
    case = next(c for c in cases if c["story"] == "X-07" and c["mode"] == "seats")
    if dim == "board":
        case["board"][0]["state"] = "verdict"
    elif dim == "lines":
        case["lines"][0] += " "
    else:
        case["wait_state"] = "all-answered"
    assert differences(cases) == [("X-07", "seats", dim)]

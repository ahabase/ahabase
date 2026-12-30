"""The development capability map names only capabilities the index defines (AHA-0040)."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAP = ROOT / "_grid4d/implementation/implementation-ahabase-development-capability-map.md"
INDEX = ROOT / "_grid4d/ontology/ontology-capabilities-index.md"

ROW = re.compile(r"^\| (\d+) \|")
DEFINED = re.compile(r"^- \*\*([a-z][a-z0-9-]*)\*\* →", re.M)


def _rows(text: str) -> list[list[str]]:
    return [[c.strip() for c in line.split("|")[1:-1]]
            for line in text.splitlines() if ROW.match(line)]


def test_every_row_names_a_defined_capability_exactly_when_covered() -> None:
    defined = set(DEFINED.findall(INDEX.read_text(encoding="utf-8")))
    rows = _rows(MAP.read_text(encoding="utf-8"))
    assert [int(r[0]) for r in rows] == list(range(1, len(rows) + 1))
    for number, _, _, coverage, names, _ in rows:
        named = [n.strip() for n in names.split(",") if n.strip() != "-"]
        if coverage == "provided" or coverage.startswith("partial"):
            assert named, f"row {number} is covered but names no capability"
            assert set(named) <= defined, f"row {number}: {set(named) - defined} not in the index"
        else:
            assert coverage.startswith("missing"), f"row {number}: coverage {coverage!r}"
            assert not named, f"row {number} is missing but names {named}"


def test_the_summary_counts_the_rows() -> None:
    text = MAP.read_text(encoding="utf-8")
    rows = _rows(text)
    provided = sum(r[3] == "provided" for r in rows)
    partial = sum(r[3].startswith("partial") for r in rows)
    assert f"The base provides {provided} of the {len(rows)} rows and part of {partial} more." in text

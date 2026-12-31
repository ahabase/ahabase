"""The capability map: what developing the Epic needs, and what the base covers, generated.

A capability map is an implementation document carrying two things: a
declaration of needs (the fenced ``yaml`` block of its ``## Needs``
section) and the capability-map markers, between which the table is
generated. Each need declares its text, its use class, its priority row
and its parts; each part names the capability that covers it (``by``) or
none. Everything else is derived:

- a part is covered when the capabilities index defines its ``by`` and
  the package's code declares it (a ``Capability:`` line);
- a need is provided when every part is covered, partial when some are
  (the cell names the parts not provided), missing when none are;
- the base-capability cell names the covering capabilities, in part order;
- the summary sentence counts the rows.

Completeness: every capability the index defines is named by a part or
declared outside the development path with a reason; anything else is a
finding, and so is a ``by`` the index does not define or the code does
not declare. Generating again over its own output changes no byte, so a
stale map is found by comparison (``--check``, ``verify``).

Implements: implementation-ahabase-transparency-blueprint
Blueprint: implementation-ahabase-transparency-blueprint

Capability: capability-map
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import _yaml_unique
from .capabilities import CAPABILITY_RE, INDEX_NAME, INDEX_RE
from .epic import Epic

BEGIN, END = "<!-- capability-map:begin -->", "<!-- capability-map:end -->"
NEEDS = re.compile(r"^## Needs\n.*?^```yaml\n(.*?)^```", re.MULTILINE | re.DOTALL)
HEADER = "| # | Capability | Use | Coverage | Base capability | Priority row |"


class MapError(Exception):
    """The map's markers or declaration cannot be read; nothing is written."""


@dataclass
class Built:
    block: str
    rows: int = 0
    provided: int = 0
    partial: int = 0
    findings: list[str] = field(default_factory=list)


def maps(epic: Epic) -> list[Path]:
    """The Epic's capability maps: implementation documents carrying the markers."""
    if not epic.implementation.is_dir():
        return []
    return [path for path in sorted(epic.implementation.glob("*.md"))
            if BEGIN in path.read_text(encoding="utf-8", errors="replace")]


def defined(epic: Epic) -> list[str]:
    """The capability names the index defines, in index order."""
    index = epic.ontology / INDEX_NAME
    if not index.exists():
        return []
    return INDEX_RE.findall(index.read_text(encoding="utf-8", errors="replace"))


def declared(epic: Epic) -> set[str]:
    """The capability names the package's code declares."""
    if epic.package is None or not epic.package.is_dir():
        return set()
    names: set[str] = set()
    for py_file in epic.package.rglob("*.py"):
        names |= set(CAPABILITY_RE.findall(py_file.read_text(encoding="utf-8", errors="replace")))
    return names


def _declaration(text: str, source: str) -> dict:
    match = NEEDS.search(text)
    if not match:
        raise MapError(f"{source}: no fenced yaml block under '## Needs' - nothing was written")
    try:
        data = _yaml_unique.load(match.group(1), source, strict=True)
    except Exception as error:  # yaml syntax or a duplicated key
        raise MapError(f"{source}: the needs declaration does not parse: {error}") from error
    if not isinstance(data, dict) or not isinstance(data.get("groups"), list):
        raise MapError(f"{source}: the needs declaration carries no 'groups' list")
    return data


def _cell(value: object) -> str:
    return str(value).replace("|", "\\|").strip()


def build(text: str, source: str, index_names: list[str], code_names: set[str]) -> Built:
    """The generated block and its findings, from the document's declaration."""
    data = _declaration(text, source)
    known = set(index_names)
    built = Built(block="")
    named: set[str] = set()
    lines: list[str] = []
    number = 0
    for group in data["groups"]:
        lines += [f"### {_cell(group.get('title', ''))}", "", HEADER, "|---|---|---|---|---|---|"]
        for need in group.get("needs") or []:
            number += 1
            covered, uncovered = [], []
            for part in need.get("parts") or []:
                by = part.get("by")
                if by:
                    named.add(by)
                    if by not in known:
                        built.findings.append(f"row {number}: '{by}' is not defined in "
                                              f"ontology/{INDEX_NAME}")
                    elif by not in code_names:
                        built.findings.append(f"row {number}: '{by}' is defined but no code "
                                              f"declares it (a `Capability: {by}` line)")
                if by and by in known and by in code_names:
                    if by not in covered:
                        covered.append(by)
                else:
                    uncovered.append(_cell(part.get("part", "")))
            if covered and not uncovered:
                coverage = "provided"
                built.provided += 1
            elif covered:
                coverage = "partial - not provided: " + "; ".join(uncovered)
                built.partial += 1
            else:
                coverage = "missing"
            if need.get("note"):
                coverage += f" ({_cell(need['note'])})"
            lines.append(f"| {number} | {_cell(need.get('need', ''))} | {_cell(need.get('use', ''))} "
                         f"| {coverage} | {', '.join(covered) or '-'} "
                         f"| {_cell(need.get('priority', 'none'))} |")
        lines.append("")
    built.rows = number
    lines.append(f"The base provides {built.provided} of the {built.rows} rows "
                 f"and part of {built.partial} more.")
    built.block = "\n".join(lines)

    outside = data.get("outside") or []
    for entry in outside:
        name = entry.get("capability")
        if name not in known:
            built.findings.append(f"outside: '{name}' is not defined in ontology/{INDEX_NAME}")
        if not str(entry.get("reason") or "").strip():
            built.findings.append(f"outside: '{name}' carries no reason")
        if name in named:
            built.findings.append(f"outside: '{name}' is also named by a row")
    accounted = named | {entry.get("capability") for entry in outside}
    for name in index_names:
        if name not in accounted:
            built.findings.append(f"unaccounted: '{name}' is defined in the index but no row "
                                  f"names it and it is not declared outside")
    return built


def render(text: str, block: str, source: str) -> str:
    """The document with the block between its one balanced pair of markers."""
    begins, ends = text.count(BEGIN), text.count(END)
    if not (begins == ends == 1 and text.index(BEGIN) < text.index(END)):
        raise MapError(f"{source}: the capability-map markers are unbalanced ({begins} begin, "
                       f"{ends} end) - repair them by hand; nothing was written")
    return re.sub(re.escape(BEGIN) + r".*?" + re.escape(END),
                  lambda _: f"{BEGIN}\n{block}\n{END}", text, count=1, flags=re.DOTALL)


def expected(epic: Epic) -> list[tuple[Path, str, str, Built]]:
    """Every map's (path, current text, wanted text, built map)."""
    index_names, code_names = defined(epic), declared(epic)
    out = []
    for path in maps(epic):
        current = path.read_text(encoding="utf-8", errors="replace")
        source = path.relative_to(epic.root).as_posix()
        built = build(current, source, index_names, code_names)
        out.append((path, current, render(current, built.block, source), built))
    return out

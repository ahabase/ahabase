"""The decision history: every answered ask of the Epic, grouped by the capabilities it concerns.

A history document is an implementation document carrying the
decision-history markers, between which the table is generated from the
``D-<n>`` entries of every story document (``decision.history``). Each
entry is listed under every capability it concerns, the capabilities
grouped under the capabilities index's own ``###`` headings, in index
order; within a capability the entries run by answer date, open asks
last. The Human, 2027-01-01 (AHA-0045): an answered decision is the
default the next time the same question comes up - the history is where
the LLM looks before it asks.

An entry names its capabilities in its own ``**Concerns:**`` field. An
entry of a completed story is a frozen record (an answered decision is
not edited), so the history document classifies it instead, in the
fenced ``yaml`` block of its ``## Classification`` section: one key
``<STORY> D-<k>`` per entry, its value one capability name or a list.
Findings - printed, never a reason to skip the write, because the table
states their consequence (an entry classified nowhere is listed under
"Not classified"): an entry classified nowhere; a classification of an
entry that carries its own field (the fact would live in two places) or
of no entry; a capability the index does not define. Generating again
over its own output changes no byte, so a stale history is found by
comparison (``--check``, ``verify``).

Implements: implementation-decision-check-blueprint
Blueprint: implementation-decision-check-blueprint

Capability: decision-history
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import _yaml_unique, decision
from .capabilities import INDEX_NAME, INDEX_RE
from .epic import Epic

BEGIN, END = "<!-- decision-history:begin -->", "<!-- decision-history:end -->"
SECTION = re.compile(r"^## Classification\n(.*?)(?=^## |\Z)", re.MULTILINE | re.DOTALL)
FENCE = re.compile(r"^```yaml\n(.*?)^```$", re.MULTILINE | re.DOTALL)
HEADER = "| Decision | Question | Chosen | Answered | Precedent | State |"
UNCLASSIFIED = "Not classified"
UNGROUPED = "Ungrouped"


class HistoryError(Exception):
    """The markers or the classification cannot be read; nothing is written."""


@dataclass
class Built:
    block: str
    findings: list[str] = field(default_factory=list)


def documents(epic: Epic) -> list[Path]:
    """The Epic's history documents: implementation documents carrying the markers."""
    if not epic.implementation.is_dir():
        return []
    return [path for path in sorted(epic.implementation.glob("*.md"))
            if BEGIN in path.read_text(encoding="utf-8", errors="replace")]


def index_groups(epic: Epic) -> list[tuple[str, list[str]]]:
    """The capabilities index's ``###`` groups and the names each defines, in index order."""
    index = epic.ontology / INDEX_NAME
    if not index.is_file():
        return []
    groups: list[tuple[str, list[str]]] = []
    for line in index.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("### "):
            groups.append((line[4:].strip(), []))
            continue
        name = INDEX_RE.match(line)
        if name:
            if not groups:  # a name above every heading stays defined, as validate reads it
                groups.append((UNGROUPED, []))
            groups[-1][1].append(name.group(1))
    return groups


def classification(text: str, source: str) -> dict[str, list[str]]:
    """The declared capabilities per entry key; empty when the section is absent.

    A section present without a readable ``yaml`` fence is refused, as the
    markers are: read as absent it would unclassify every frozen entry.
    """
    section = SECTION.search(text)
    if not section:
        return {}
    match = FENCE.search(section.group(1))
    if not match:
        raise HistoryError(f"{source}: the classification carries no readable yaml fence - "
                           "repair it by hand; nothing was written")
    try:
        data = _yaml_unique.load(match.group(1), source, strict=True)
    except Exception as error:  # yaml syntax or a duplicated key
        raise HistoryError(f"{source}: the classification does not parse: {error}") from error
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise HistoryError(f"{source}: the classification is not a mapping of entry to capabilities")
    out = {}
    for key, value in data.items():
        values = value if isinstance(value, list) else [value]
        out[str(key)] = [str(name) for name in values]
    return out


def _cell(value: str) -> str:
    return " ".join(value.split()).replace("|", "\\|") or "-"


def _state(record: decision.Record) -> str:
    if record.superseded_by:
        return "superseded by " + ", ".join(record.superseded_by)
    return "in force" if record.chosen else "open"


def _row(record: decision.Record) -> str:
    chosen = f"{record.chosen} - {record.chosen_name}" if record.chosen else "-"
    cells = [f"[{record.story}]({record.story}) D-{record.number} - {record.title}", record.question,
             chosen, record.answered or "-", record.precedent or "-", _state(record)]
    return "| " + " | ".join(_cell(cell) for cell in cells) + " |"


def build(text: str, source: str, records: list[decision.Record],
          groups: list[tuple[str, list[str]]]) -> Built:
    """The generated block and the classification's findings."""
    declared = classification(text, source)
    known = {name for _, names in groups for name in names}
    keys = {record.key for record in records}
    findings = []
    for key in declared:
        if key not in keys:
            findings.append(f"{source}: classifies {key}, which is no entry")
    placed: dict[str, list[decision.Record]] = {}
    unclassified = []
    for record in records:
        own = record.concerns
        if own and record.key in declared:
            findings.append(f"{source}: classifies {record.key}, which names its own concerns - "
                            "the fact lives in one place")
        names = own or declared.get(record.key, [])
        for name in names:
            if name not in known:
                findings.append(f"{record.key}: concerns {name}, which the capabilities index "
                                "does not define")
        valid = [name for name in names if name in known]
        if not names:
            findings.append(f"{record.key}: classified nowhere - name its concerns")
        if not valid:
            unclassified.append(record)
        for name in valid:
            placed.setdefault(name, []).append(record)
    stories = {record.story for record in records}
    force = sum(1 for r in records if r.chosen and not r.superseded_by)
    superseded = sum(1 for r in records if r.superseded_by)
    open_ = sum(1 for r in records if not r.chosen and not r.superseded_by)
    lines = [f"{len(records)} decisions in {len(stories)} stories: {force} in force, "
             f"{superseded} superseded, {open_} open; {len(placed)} capabilities concerned."]
    sections = [(group, [name for name in names if name in placed]) for group, names in groups]
    for group, names in sections:
        if not names:
            continue
        lines += ["", f"### {group}"]
        for name in names:
            lines += ["", f"#### {name}", "", HEADER, "|---|---|---|---|---|---|"]
            lines += [_row(record) for record in placed[name]]
    if unclassified:
        lines += ["", f"### {UNCLASSIFIED}", "", HEADER, "|---|---|---|---|---|---|"]
        lines += [_row(record) for record in unclassified]
    return Built(block="\n".join(lines), findings=findings)


def render(text: str, block: str, source: str) -> str:
    """The document with the block between its one balanced pair of markers."""
    begins, ends = text.count(BEGIN), text.count(END)
    if not (begins == ends == 1 and text.index(BEGIN) < text.index(END)):
        raise HistoryError(f"{source}: the decision-history markers are unbalanced ({begins} begin, "
                           f"{ends} end) - repair them by hand; nothing was written")
    return re.sub(re.escape(BEGIN) + r".*?" + re.escape(END),
                  lambda _: f"{BEGIN}\n{block}\n{END}", text, count=1, flags=re.DOTALL)


def expected(epic: Epic) -> list[tuple[Path, str, str, Built]]:
    """Every history document's (path, current text, wanted text, built history)."""
    paths = documents(epic)
    if not paths:
        return []
    records, groups = decision.history(epic.grid), index_groups(epic)
    out = []
    for path in paths:
        current = path.read_text(encoding="utf-8", errors="replace")
        source = path.relative_to(epic.root).as_posix()
        built = build(current, source, records, groups)
        out.append((path, current, render(current, built.block, source), built))
    return out

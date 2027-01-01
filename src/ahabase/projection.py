"""Every base projection of an Epic: the ontology maps, the capability maps, the decision history.

One reading shared by the projection door, ``verify`` and the story
completion (AHA-0046 R4): ``scopes`` returns each projection's path, its
current text, the text generated now and its label, with the findings of
the declarations; ``regenerate`` writes every stale one. The ontology map
counts only where its markers already stand - an index that never
carried the map, or a tree without an index, is not stale. Unreadable
markers or a declaration that does not parse are findings, never a write.

Implements: implementation-ahabase-transparency-blueprint
Blueprint: implementation-ahabase-transparency-blueprint

Capability: capability-map
"""

from __future__ import annotations

from pathlib import Path

from . import capability_map, decision_history, ontology_map
from .epic import Epic, EpicError

Scope = tuple[Path, str, str, str]


def scopes(epic: Epic) -> tuple[list[Scope], list[str]]:
    """Every base projection's (path, current, wanted, label) and the declarations' findings."""
    out: list[Scope] = []
    findings: list[str] = []
    if any(epic.ontology.glob("00-*-ontology-index.md")):  # a tree with no index carries no map
        try:
            for path, current, wanted, _ in ontology_map.expected_scopes(epic):
                if ontology_map.BEGIN in current:
                    out.append((path, current, wanted, "ontology map"))
        except (ontology_map.MarkerError, EpicError) as error:
            findings.append(f"ontology map: {error}")
    try:
        for path, current, wanted, built in capability_map.expected(epic):
            out.append((path, current, wanted, "capability map"))
            source = path.relative_to(epic.root).as_posix()
            findings += [f"capability map: {source} - {finding}" for finding in built.findings]
    except capability_map.MapError as error:
        findings.append(f"capability map: {error}")
    try:
        for path, current, wanted, built in decision_history.expected(epic):
            out.append((path, current, wanted, "decision history"))
            findings += [f"decision history: {finding}" for finding in built.findings]
    except decision_history.HistoryError as error:
        findings.append(f"decision history: {error}")
    return out, findings


def regenerate(epic: Epic) -> tuple[list[Scope], list[str]]:
    """Write every stale projection; return the scopes written and the findings.

    A finding does not stop the write: the table states the finding's
    consequence (an undefined capability covers nothing)."""
    found, findings = scopes(epic)
    written = [scope for scope in found if scope[1] != scope[2]]
    for path, _, wanted, _ in written:
        path.write_text(wanted, encoding="utf-8")
    return written, findings

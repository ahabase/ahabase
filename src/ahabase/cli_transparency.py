"""``ahabase ontology graph`` and ``ahabase verify``: the transparency door of the CLI.

Both read an Epic's tree (``--root``, default the current directory) and
print; only ``ontology graph`` without ``--check`` writes, and only the
ontology map between its markers - in the Epic's ontology index and each
subepic's (maps render at their own level). Exit codes:
0 holds, 1 a finding (a divergence, a stale map), 2 a usage problem or a
tree that is not an Epic.

``projection`` regenerates every base projection (the ontology maps, the
capability maps and the decision history; ``--check`` writes nothing).

``verify`` checks four things, one exit code: the lineage (concept ->
implementation blueprint -> code, both directions), the capability
vocabulary (every ``Capability:`` name the code declares is defined in
the Epic's capabilities index) and the open-zone link containment (every
link of the Epic's documents resolves within the repository or is a knowledge-map hook row that
declares itself), and the projections (each one current, each capability
map's declaration without a finding).

Implements: implementation-ahabase-transparency-blueprint
Blueprint: implementation-ahabase-transparency-blueprint

Capability: lineage-validation
"""

from __future__ import annotations

import difflib
import sys
from pathlib import Path

import click

from . import capabilities, capability_map, containment, decision_history, lineage, ontology_map
from .epic import EpicError, load

ROOT = click.option("--root", type=click.Path(file_okay=False, path_type=Path), default=".",
                    show_default=True, help="The Epic's directory (the one holding _grid4d/).")


def _epic(root: Path):
    try:
        return load(root)
    except EpicError as error:
        click.echo(f"ahabase: {error}", err=True)
        sys.exit(2)


@click.group()
def ontology():
    """The Epic's ontology."""


@ontology.command()
@ROOT
@click.option("--check", is_flag=True, help="Write nothing; exit 1 when the map is stale.")
def graph(root: Path, check: bool):
    """Generate the ontology map into each ontology index (between its markers).

    The Epic's index first, then every subepic's - maps render at their
    own level.

    Capability: ontology-projection
    """
    epic = _epic(root)
    try:
        scopes = ontology_map.expected_scopes(epic)
    except EpicError as error:
        click.echo(f"ahabase: {error}", err=True)
        sys.exit(2)
    except ontology_map.MarkerError as error:
        click.echo(f"ontology map: {error}")
        sys.exit(1)

    def summary(built: ontology_map.Map) -> str:
        return f"{built.concepts} concepts, {built.facets} facets, {built.edges} relations"

    stale = [scope for scope in scopes if scope[1] != scope[2]]
    if check:
        for path, current, wanted, built in scopes:
            if current == wanted:
                click.echo(f"ontology map: current in {path.name} ({summary(built)})")
        for path, current, wanted, _ in stale:
            click.echo(f"ontology map: stale in {path.name} - run `ahabase ontology graph`")
            diff = difflib.unified_diff(current.splitlines(), wanted.splitlines(),
                                        "committed", "generated", lineterm="", n=1)
            for line in list(diff)[:40]:
                click.echo(f"  {line}")
        sys.exit(1 if stale else 0)
    for path, current, wanted, built in scopes:
        if current != wanted:
            path.write_text(wanted, encoding="utf-8")
            click.echo(f"ontology map: written to {path.name} ({summary(built)})")
        else:
            click.echo(f"ontology map: unchanged in {path.name} ({summary(built)})")


def _projections(epic) -> tuple[list[tuple[Path, str, str, str]], list[str]]:
    """Every base projection's (path, current, wanted, label) and the maps' findings.

    The ontology map counts only where its markers already stand - an
    index that never carried the map is not stale. Unreadable markers or a
    declaration that does not parse are findings, never a write.
    """
    out: list[tuple[Path, str, str, str]] = []
    findings: list[str] = []
    try:
        for path, current, wanted, _ in ontology_map.expected_scopes(epic):
            if ontology_map.BEGIN in current:
                out.append((path, current, wanted, "ontology map"))
    except ontology_map.MarkerError as error:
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


@click.command()
@ROOT
@click.option("--check", is_flag=True, help="Write nothing; exit 1 when a projection is stale.")
def projection(root: Path, check: bool):
    """Generate every base projection: the ontology maps, the capability maps, the decision history.

    The command a completion runs, so that every release carries current
    projections. A finding of a map's declaration is printed and turns the
    exit code to 1; the table is still written, because it states the
    finding's consequence (an undefined capability covers nothing).

    Capability: capability-map
    """
    epic = _epic(root)
    scopes, findings = _projections(epic)
    for line in findings:
        click.echo(line)
    stale = 0
    for path, current, wanted, label in scopes:
        name = path.relative_to(epic.root).as_posix()
        if current == wanted:
            click.echo(f"{label}: current in {name}")
        elif check:
            stale += 1
            click.echo(f"{label}: stale in {name} - run `ahabase projection`")
        else:
            path.write_text(wanted, encoding="utf-8")
            click.echo(f"{label}: written to {name}")
    sys.exit(1 if stale or findings else 0)


@click.command()
@ROOT
def verify(root: Path):
    """Check the Epic: lineage both directions, the capability vocabulary, the open-zone links.

    Capability: lineage-validation
    """
    epic = _epic(root)
    findings = 0

    result = lineage.compute(epic)
    for line in lineage.report(result):
        click.echo(line)
    findings += 0 if result.holds else 1

    caps = capabilities.compute(epic)
    for line in capabilities.report(caps):
        click.echo(line)
    findings += 0 if caps.holds else 1

    links = containment.compute(epic)
    for line in containment.report(links):
        click.echo(line)
    findings += 0 if links.holds else 1

    scopes, map_findings = _projections(epic)
    stale = [(path, label) for path, current, wanted, label in scopes if current != wanted]
    for line in map_findings:
        click.echo(line)
    for path, label in stale:
        click.echo(f"PROJECTION stale: {label} in {path.relative_to(epic.root).as_posix()} - "
                   f"run `ahabase projection`")
    if not stale and not map_findings:
        click.echo(f"projections: current ({len(scopes)} checked)")
    findings += 0 if not stale and not map_findings else 1

    sys.exit(0 if findings == 0 else 1)

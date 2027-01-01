"""The decision entries of a story: the shape of every ask to the Human, checked (AHA-0038, R5).

A story's ``### Decisions`` block (under ``## Notes``) holds one entry
per ask the LLM put to the Human, numbered ``D-1``, ``D-2``, ... An
entry starts with a bold ``**D-<n> ...**`` line and carries its parts
as top-level bullets::

    **D-1 - <title>** (<context>, <date>)

    - **Situation:** the picture at the coarsest level where the options differ
    - **Question:** one sentence, ending in '?'
    - **Options:**
      - **A - <name>** - enables: ...; excludes: ...; obliges: ...
      - **B - <name>** - enables: ...; excludes: ...; obliges: ...
    - **Answer:** A (Human, 2026-12-29)
    - **Changed:** `path/one`, `path/two` (or: none)
    - **Supersedes:** D-<k> or <STORY> D-<k> (optional)

What is checked - the shape, never the judgement: the numbering runs
1, 2, 3 without gaps; the situation and the question are present, the
question ends in '?'; at least two options, each naming what it
enables, excludes and obliges; two options whose consequence text is
identical are flagged (a lint - a material difference stays with
review and the Human); an answer names one of the options and carries
a date; an answered entry says what it changed, and every path it
names exists inside the Epic; a supersession names an earlier entry that exists. An
entry with no answer yet is an ask still open - a finding only once
the story is completed. The situation carries a picture (AHA-0039): a
markdown table (its delimiter row), a fenced block or an image link
that resolves inside the Epic, indented under the Situation bullet; a
completed story is a record and is not re-judged for it (drawing a
picture into an old ask afterwards would falsify the record).

Stated coverage: well-formed HTML comments and fenced code blocks
(backtick or tilde fences) are removed from the whole document before
the block's start and end are sought, so a heading-like line inside
them neither starts or ends the block nor reads as an entry; an
unclosed comment or fence is malformed input: depending on a later
terminator it either swallows what follows or leaks into the check,
so results on such input are not trustworthy (the pattern's guidance rides a comment); the block
ends at the next heading of level 1 to 3; only the first ``###
Decisions`` block of a document is checked (the pattern places one);
a changed path is relative and stays inside the Epic's root; a story
counts as completed when its status is exactly ``completed``; a
picture is sought only in the Situation field's lines (a table or fence
at column 0 ends the field and does not count): a table is a delimiter
row (dash cells, at least one pipe) under a row with the same number
of cells, a fence is an opening line and a later closing line of the
same marker, at least as long, an image link resolves from the story document's folder; whether the question contains
its answer, whether the picture is minimal, at the coarsest level and
evidenced, and whether the options differ materially are judgement -
not checked.

Implements: implementation-decision-check-blueprint
Blueprint: implementation-decision-check-blueprint

Capability: grid4d-format
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

_BLOCK = re.compile(r"^### Decisions[ \t]*$", re.MULTILINE)
_END = re.compile(r"^#{1,3} ", re.MULTILINE)
_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
_FENCE = re.compile(r"^(```|~~~).*?^\1[ \t]*$", re.DOTALL | re.MULTILINE)
_ENTRY = re.compile(r"^\*\*D-(\d+)\b", re.MULTILINE)
_FIELD = re.compile(r"^- \*\*([A-Z][a-z]+):\*\*[ \t]*(.*)$")
_OPTION = re.compile(r"^[ \t]+- \*\*([^*]+)\*\*[ \t]*(.*)$")
_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
_CODE = re.compile(r"`([^`]+)`")
_SUPERSEDES = re.compile(r"^(?:(?P<story>[A-Z][A-Z0-9-]*-\d+) )?D-(?P<n>\d+)$")
CONSEQUENCES = ("enables:", "excludes:", "obliges:")
_SEPARATOR = re.compile(r"^\|?[ \t]*:?-+:?[ \t]*(\|[ \t]*:?-+:?[ \t]*)*\|?$")  # GFM delimiter row
_FENCE_OPEN = re.compile(r"^(`{3,}|~{3,})")  # the whole run: a closer is at least as long
_IMAGE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)\)")


@dataclass
class Entry:
    """One ``D-<n>`` entry: its number, its fields, its options in order."""

    number: int
    fields: dict[str, str] = field(default_factory=dict)
    options: list[tuple[str, str]] = field(default_factory=list)  # (label, consequences)
    lines: dict[str, list[str]] = field(default_factory=dict)  # each field's lines, stripped
    heading: str = ""  # the entry's first line after ``**D-<n>``: its title and context
    names: dict[str, str] = field(default_factory=dict)  # option label -> its name


def block(text: str) -> str | None:
    """The body of the ``### Decisions`` block, comments and fences removed; None when absent."""
    clean = _FENCE.sub("", _COMMENT.sub("", text))
    start = _BLOCK.search(clean)
    if start is None:
        return None
    rest = clean[start.end():]
    end = _END.search(rest)
    return rest[:end.start()] if end else rest


def entries(body: str) -> list[Entry]:
    """Parse the block body into entries; text before the first entry is ignored."""
    starts = list(_ENTRY.finditer(body))
    parsed = []
    for i, start in enumerate(starts):
        chunk = body[start.start():starts[i + 1].start() if i + 1 < len(starts) else len(body)]
        entry = Entry(number=int(start.group(1)), heading=chunk.splitlines()[0][start.end() - start.start():])
        current: str | None = None
        for line in chunk.splitlines()[1:]:
            top = _FIELD.match(line)
            if top:
                current = top.group(1)
                entry.fields[current] = top.group(2).strip()
                entry.lines[current] = [top.group(2).strip()]
                continue
            option = _OPTION.match(line)
            if option and current == "Options":
                label, _, name = option.group(1).partition(" - ")
                label = label.strip()
                entry.options.append((label, option.group(2).strip()))
                entry.names[label] = name.strip()
                continue
            if line.strip() and not line[0].isspace():
                current = None  # unindented prose after the bullets: the entry's fields end
                continue
            if line.strip() and current is not None:  # an indented continuation line
                if current == "Options" and entry.options:
                    label, text = entry.options[-1]
                    entry.options[-1] = (label, f"{text} {line.strip()}")
                else:
                    entry.fields[current] = f"{entry.fields[current]} {line.strip()}".strip()
                    entry.lines[current].append(line.strip())
        parsed.append(entry)
    return parsed


def _supersession_target(story_folder: Path, story: str, number: int) -> bool:
    """Whether ``<story> D-<number>`` exists in the story folder or its history."""
    for folder in (story_folder, story_folder / "history"):
        path = folder / f"{story}.md"
        if path.is_file():
            body = block(path.read_text(encoding="utf-8", errors="replace")) or ""
            return any(e.number == number for e in entries(body))
    return False


def _cells(row: str) -> int:
    """The number of cells of a table row, outer pipes optional."""
    inner = row.strip()
    inner = inner[1:] if inner.startswith("|") else inner
    inner = inner[:-1] if inner.endswith("|") else inner
    return inner.count("|") + 1


def _has_picture(lines: list[str], root: Path, story_folder: Path) -> bool:
    """Whether the Situation lines carry a table, a closed fence or an image resolving inside root."""
    for i, line in enumerate(lines):
        if (i and "|" in line and _SEPARATOR.match(line)
                and _cells(lines[i - 1]) == _cells(line)):
            return True
        opening = _FENCE_OPEN.match(line)
        if opening and any(later.startswith(opening.group(1)) and not later.strip(opening.group(1)).strip()
                           for later in lines[i + 1:]):
            return True
    for target in _IMAGE.findall(" ".join(lines)):
        if "://" in target or Path(target).is_absolute():
            continue
        path = (story_folder / target).resolve()
        if root.resolve() in path.parents and path.is_file():
            return True
    return False


def _archived(target: Path) -> bool:
    """Whether a story-folder path now lives in ``history/`` beside it - the
    archive moves completed sets there, and a record naming the path it had
    stays true (AHA-0040)."""
    return target.parent.name == "story" and (target.parent / "history" / target.name).is_file()


def check(text: str, root: Path, story_folder: Path, completed: bool) -> list[str]:
    """Every shape violation of the story's decision entries, as ``D-<n>: <detail>`` lines."""
    body = block(text)
    if body is None:
        return []
    problems: list[str] = []
    found = entries(body)
    for expected, entry in enumerate(found, start=1):
        tag = f"D-{entry.number}"
        if entry.number != expected:
            problems.append(f"{tag}: numbered out of sequence (expected D-{expected})")
        for part in ("Situation", "Question"):
            if not entry.fields.get(part):
                problems.append(f"{tag}: no {part.lower()}")
        situation = entry.fields.get("Situation", "")
        if situation and not completed and not _has_picture(entry.lines["Situation"], root,
                                                           story_folder):
            problems.append(f"{tag}: the situation carries no picture (a table, a fenced "
                            "block or an image inside the Epic, indented under the bullet)")
        question = entry.fields.get("Question", "")
        if question and not question.rstrip().endswith("?"):
            problems.append(f"{tag}: the question does not end in '?'")
        if len(entry.options) < 2:
            problems.append(f"{tag}: {len(entry.options)} option(s) - an ask offers at least two")
        seen: dict[str, str] = {}
        for label, consequences in entry.options:
            for word in CONSEQUENCES:
                if word not in consequences:
                    problems.append(f"{tag}: option {label} names no '{word[:-1]}'")
            key = " ".join(consequences.lower().split())
            if key and key in seen:
                problems.append(f"{tag}: options {seen[key]} and {label} carry identical "
                                "consequences - an ask whose options lead to the same place "
                                "is not asked")
            seen.setdefault(key, label)
        answer = entry.fields.get("Answer")
        if not answer:
            if completed:
                problems.append(f"{tag}: unanswered in a completed story")
        else:
            labels = {label for label, _ in entry.options}
            chosen = re.split(r"[\s(,.]", answer.strip(), maxsplit=1)[0]
            if chosen not in labels:
                problems.append(f"{tag}: the answer names no option ({chosen!r} not in "
                                f"{', '.join(sorted(labels)) or 'none'})")
            if not _DATE.search(answer):
                problems.append(f"{tag}: the answer carries no date (YYYY-MM-DD)")
            changed = entry.fields.get("Changed")
            if not changed:
                problems.append(f"{tag}: answered but says nothing of what it changed")
            elif changed.strip().rstrip(".").lower() != "none":
                paths = _CODE.findall(changed)
                if not paths:
                    problems.append(f"{tag}: 'Changed' names no path in backticks (or: none)")
                for path in paths:
                    target = (root / path).resolve()
                    if Path(path).is_absolute() or root.resolve() not in target.parents:
                        problems.append(f"{tag}: changed path leaves the Epic: {path}")
                    elif not target.exists() and not _archived(target):
                        problems.append(f"{tag}: changed path does not exist: {path}")
        supersedes = entry.fields.get("Supersedes")
        if supersedes:
            target = _SUPERSEDES.match(supersedes.strip().rstrip("."))
            if target is None:
                problems.append(f"{tag}: 'Supersedes' reads D-<k> or <STORY> D-<k>")
            elif target.group("story") is None:
                k = int(target.group("n"))
                if k >= entry.number or all(e.number != k for e in found):
                    problems.append(f"{tag}: supersedes D-{k}, no earlier entry of this story")
            elif not _supersession_target(story_folder, target.group("story"), int(target.group("n"))):
                problems.append(f"{tag}: supersedes {supersedes.strip()}, which does not exist")
    return problems


_STORY_STEM = re.compile(r"^[A-Z][A-Z0-9-]*-\d+$")  # a story document, not its -tests or -map


@dataclass
class Record:
    """One entry of the decision history: where it was asked, what was chosen, what replaced it."""

    story: str
    number: int
    title: str
    asked: str | None  # the date of the heading's context
    question: str
    chosen: str | None  # the option label the answer names; None while the ask is open
    chosen_name: str
    answered: str | None  # the answer's date
    precedent: str | None
    supersedes: str | None  # the earlier entry, as ``<STORY> D-<k>``
    concerns: list[str] = field(default_factory=list)  # the capabilities it concerns
    superseded_by: list[str] = field(default_factory=list)

    @property
    def key(self) -> str:
        return f"{self.story} D-{self.number}"


def story_documents(grid: Path) -> list[Path]:
    """Every story document under ``grid`` - active and archived, the Epic's and each subepic's."""
    folders = [grid / "story"] + sorted((grid / "subepic").glob("*/story"))
    paths = []
    for folder in folders:
        for sub in (folder, folder / "history"):
            paths += [p for p in sorted(sub.glob("*.md")) if _STORY_STEM.match(p.stem)]
    return paths


def _record(story: str, entry: Entry) -> Record:
    title, _, context = entry.heading.partition("**")
    asked = _DATE.search(context)
    answer = entry.fields.get("Answer", "").strip()
    chosen = re.split(r"[\s(,.]", answer, maxsplit=1)[0] if answer else None
    if chosen is not None and chosen not in entry.names:
        chosen = None  # an answer naming no option is the check's finding, not a choice
    answered = _DATE.search(answer) if chosen else None
    supersedes = entry.fields.get("Supersedes", "").strip().rstrip(".")
    target = _SUPERSEDES.match(supersedes) if supersedes else None
    return Record(
        story=story, number=entry.number, title=title.strip(" -\t"),
        asked=asked.group(0) if asked else None,
        question=entry.fields.get("Question", ""),
        chosen=chosen, chosen_name=entry.names.get(chosen, "") if chosen else "",
        answered=answered.group(0) if answered else None,
        precedent=entry.fields.get("Precedent") or None,
        supersedes=(f"{target.group('story') or story} D-{target.group('n')}" if target else None),
        concerns=names(entry.fields.get("Concerns", "")))


def names(value: str) -> list[str]:
    """The comma-separated names of a field, backticks and a final period removed."""
    return [name.strip(" `") for name in value.strip().rstrip(".").split(",") if name.strip(" `")]


def _reference(value: str, story: str) -> str | None:
    """``<STORY> D-<k>`` for a reference to an entry (``D-<k>`` is of ``story``); None when malformed."""
    target = _SUPERSEDES.match(value.strip().rstrip("."))
    return f"{target.group('story') or story} D-{target.group('n')}" if target else None


def check_links(text: str, story: str, records: list[Record], capabilities: set[str] | None,
                completed: bool) -> list[str]:
    """The precedent and the concerns of every entry of a story that is not completed (AHA-0045).

    Each entry names its ``Precedent`` - an entry already answered, other
    than itself, whose question it repeats, or ``none`` - and the
    capabilities it ``Concerns``. "Earlier" is the answer, not the number
    or the ask date: an open ask is resolved by an answer that landed
    after it was asked, the default the next time;
    a completed story is a record and is not re-judged. An Epic whose
    capabilities index defines none (``capabilities`` None) has no key to group by, so
    its entries name no concerns; the precedent is required everywhere.
    """
    body = block(text)
    if body is None or completed:
        return []
    answered = {record.key for record in records if record.chosen}
    known = {record.key for record in records}
    problems = []
    for entry in entries(body):
        tag = f"D-{entry.number}"
        precedent = entry.fields.get("Precedent", "").strip()
        if not precedent:
            problems.append(f"{tag}: no precedent - name the earlier entry it repeats, "
                            "or none after searching the decision history")
        elif precedent.rstrip(".").lower() != "none":
            key = _reference(precedent, story)
            if key is None:
                problems.append(f"{tag}: 'Precedent' reads <STORY> D-<k>, D-<k> or none")
            elif key == f"{story} {tag}" or key not in known:
                problems.append(f"{tag}: precedent {precedent} is no earlier entry")
            elif key not in answered:
                problems.append(f"{tag}: precedent {precedent} is still open - "
                                "only an answered entry is a precedent")
        if capabilities is None:
            continue
        concerns = names(entry.fields.get("Concerns", ""))
        if not concerns:
            problems.append(f"{tag}: no concerns - name the capabilities of the index it concerns")
        for name in concerns:
            if name not in capabilities:
                problems.append(f"{tag}: concerns {name}, which the capabilities index "
                                "does not define")
    return problems


def history(grid: Path) -> list[Record]:
    """One record per entry of every story document under ``grid``, each successor linked back.

    Ordered by the answer's date (open asks last), then story and number.
    """
    records = []
    for path in story_documents(grid):
        body = block(path.read_text(encoding="utf-8", errors="replace"))
        if body:
            records += [_record(path.stem, entry) for entry in entries(body)]
    by_key = {record.key: record for record in records}
    for record in records:
        if record.supersedes in by_key:
            by_key[record.supersedes].superseded_by.append(record.key)
    return sorted(records, key=lambda r: (r.answered is None, r.answered or "", r.story, r.number))

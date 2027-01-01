"""``ahabase review``: the review board's door (AHA-0044).

Two commands over a chat journal, both pure reads: ``board`` (each
seat's latest request, the verdict that answers it, the commit it
names and the delta to the story tip) and ``wait`` (look again every
``--interval`` seconds until a changes verdict, every seat answered,
or ``--timeout``). The journal is ``--journal``, or the
``collab-chat.jsonl`` in the data directory of ``--epic``. Exit codes:
0 every seat answered (``wait``) or the board printed (``board``), 1
a changes verdict or the deadline (``wait``), 2 a usage problem.

Implements: implementation-review-board-blueprint
Blueprint: implementation-review-board-blueprint

Capability: review-board
"""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import click

from . import review
from .config import get_data_dir

JOURNAL_NAME = "collab-chat.jsonl"


@click.group()
def review_group():
    """The review board: requests, verdicts and the tip they name.

    Capability: review-board
    """


def _journal(journal: Path | None, epic: str | None) -> Path:
    if journal is not None:
        return journal
    if epic:
        return get_data_dir(epic=epic) / JOURNAL_NAME
    raise click.UsageError("name the journal: --journal PATH, or --epic EPIC "
                           f"(its data directory's {JOURNAL_NAME})")


def _seats(text: str | None) -> list[str] | None:
    return [x.strip() for x in text.split(",") if x.strip()] if text else None


STORY = click.option("--story", required=True, help="The story whose review rows to read.")
SEATS = click.option("--seats", default=None,
                     help="The round's seats, comma separated (8-char ids): exactly these.")
JOURNAL = click.option("--journal", type=click.Path(dir_okay=False, path_type=Path),
                       default=None, help="The chat journal to read.")
EPIC = click.option("--epic", default=None,
                    help=f"The epic whose data directory holds {JOURNAL_NAME}.")
REPO = click.option("--repo", type=click.Path(file_okay=False, path_type=Path), default=".",
                    show_default=True, help="The git repository the commits belong to.")


@review_group.command()
@STORY
@SEATS
@JOURNAL
@EPIC
@REPO
def board(story: str, seats: str | None, journal: Path | None, epic: str | None,
          repo: Path):
    """Show each seat's latest request, its verdict and the delta to the tip."""
    rows = review.load_journal(_journal(journal, epic))
    found = review.verdict_board(rows, story, seats=_seats(seats), include_unasked=True)
    if not found:
        click.echo(f"board {story}: no review rows")
        return
    click.echo(f"board {story}: {review.wait_state(found) or 'open'}")
    for line in review.board_lines(found, repo=repo):
        click.echo(line)


@review_group.command()
@STORY
@SEATS
@JOURNAL
@EPIC
@REPO
@click.option("--timeout", default=300, show_default=True, type=float,
              help="Seconds to wait before giving up.")
@click.option("--interval", default=2.0, show_default=True, type=float,
              help="Seconds between looks at the journal.")
def wait(story: str, seats: str | None, journal: Path | None, epic: str | None,
         repo: Path, timeout: float, interval: float):
    """Wait until a changes verdict, every seat answered, or the deadline."""
    path = _journal(journal, epic)
    until = datetime.now(timezone.utc) + timedelta(seconds=timeout)
    state, found = review.wait_verdicts(lambda: review.load_journal(path), story, until,
                                        interval=interval, seats=_seats(seats))
    click.echo(f"wait {story}: {state}")
    for line in review.board_lines(found, repo=repo):
        click.echo(line)
    sys.exit(0 if state == "all-answered" else 1)

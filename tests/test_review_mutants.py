"""The review board's mutants (AHA-0044 R3): every guarantee has a red control.

Each mutant edits ONE span of a copy of the package source (the span must
occur exactly once, so a drifted mutant fails loudly instead of testing
nothing) and runs the named tests of test_review.py against the copy in a
child interpreter; the mutant is killed when the child is red. The
unmutated copy runs the same selection green first (the positive
control), and the child proves it imported the copy.

Capability: review-board
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import ahabase

PACKAGE = Path(ahabase.__file__).parent
SUITE = Path(__file__).parent / "test_review.py"

# (id, module, span, replacement, -k selection); a tuple of spans pairs with a tuple
# of replacements, for a guarantee held by two guards
MUTANTS = [
    # the loader
    ("loader-torn-line-raises", "review.py", "        except json.JSONDecodeError:\n            continue\n",
     "        except ValueError:\n            raise\n", "test_load_journal_keeps"),
    ("loader-keeps-every-type", "review.py",
     'if isinstance(record, dict) and record.get("type") == "chat":',
     "if isinstance(record, dict):", "test_load_journal_keeps"),
    ("loader-missing-raises", "review.py", "    except FileNotFoundError:\n        return rows\n",
     "    except OSError:\n        raise\n", "test_load_journal_missing"),
    # the commit a row names
    ("tip-field-ignored", "review.py", "    if SHA.fullmatch(field):\n        return field\n", "",
     "test_commit_of_tip_field"),
    ("delta-takes-first-sha", "review.py", "return full[-1] if", "return full[0] if",
     "test_commit_of_full_sha"),
    ("announced-short-dropped", "review.py", "    if announced:\n        return announced[-1]\n",
     "", "test_commit_of_announced"),
    ("at-short-dropped", "review.py", "return found.group(1) if found else None", "return None",
     "test_commit_of_announced"),
    ("same-commit-strict", "review.py", "return a.startswith(b) or b.startswith(a)",
     "return a == b", "test_same_commit"),
    ("reply-namespace-sender-only", "review.py",
     'return str(reply.get("reply_to_installation") or reply.get("from") or "")',
     'return str(reply.get("from") or "")', "test_reply_namespace"),
    # the story tip
    ("story-tip-field-dropped", "review.py", '        return str(tipped[-1]["tip"]), "field"\n',
     "        pass\n", "test_story_tip_field"),
    ("arrow-announces-nothing", "review.py", 'return "tip now" in text or "->" in text',
     'return "tip now" in text', "test_story_tip_arrow"),
    ("story-tip-short-unannounced-kept", "review.py",
     "and (len(commit_of(m)) == 40 or _announces_tip(m))", "", "test_story_tip_text"),
    # the board
    ("board-story-filter-dropped", "review.py",
     'rows = [m for m in _chats(messages) if str(m.get("story") or "") == story]',
     "rows = _chats(messages)", "test_board_other_story"),
    ("board-commit-arm-dropped", "review.py",
     "                           or same_commit(commit_of(v), latest_commit))\n",
     "                           )\n", "test_board_verdict_at_the_commit"),
    ("board-older-request-ignored", "review.py",
     "                       and not _names_older_request(v, asked, latest)), None)",
     "                       ), None)", "test_board_late_verdict or test_board_reply_id"),
    ("reply-id-ignored", "review.py", '    if rid and any(m.get("id") for m in asked):',
     "    if False:", "test_board_reply_id"),
    ("unmatched-seq-installation-fallback", "review.py",
     '    return bool(verdict.get("reply_to_installation"))', "    return False",
     "test_board_unmatched_seq"),
    ("superseded-counts-same-commit", "review.py",
     "superseded = [m for m in asked[:-1] if not same_commit(commit_of(m), latest_commit)]",
     "superseded = list(asked[:-1])", "test_board_verdict_at_the_commit"),
    ("replied-state-dropped", "review.py", '"replied, no verdict" if replied else ', "",
     "test_board_replied"),
    ("named-seats-ignored", "review.py",
     "        requests = {seat: requests.get(seat, []) for seat in named}\n", "        pass\n",
     "test_board_named_seats"),
    ("unasked-answer-any-time", "review.py",
     "                           if str(v.get(\"ts\") or \"\") >= newest_ask), None)",
     "                           ), None)", "test_board_named_seat_without"),
    ("newest-ask-is-the-oldest", "review.py", "newest_ask = max(", "newest_ask = min(",
     "test_board_named_seat_verdict_between"),
    ("include-unasked-ignored", "review.py",
     "                requests.setdefault(str(m[\"from_session\"])[:8], [])\n", "                pass\n",
     "test_board_include_unasked"),
    # the wait
    ("wait-drops-unasked", "review.py",
     "board = verdict_board(load(), story, seats=seats, include_unasked=True)",
     "board = verdict_board(load(), story, seats=seats)", "test_wait_verdicts_sees"),
    ("rejected-not-changes", "review.py", 'in ("changes", "rejected")', 'in ("changes",)',
     "test_wait_state"),
    ("empty-board-answered", "review.py", "    if board and all(", "    if all(", "test_wait_state"),
    ("deadline-ignored", "review.py",
     '        if now() >= until:\n            return "deadline", board\n',
     '        if False:\n            return "deadline", board\n',
     "test_wait_verdicts"),
    # the delta and the lines
    ("delta-tests-class-merged", "review.py",
     '"tests" if "/tests/" in f or f.startswith("tests/") else "src"', '"src"',
     "test_delta_classes"),
    # both guards of an unknown commit (the probe and git's own refusal) at once
    ("delta-unknown-reads-empty", "review.py",
     ("    if not (sha_known(repo, commit, run) and sha_known(repo, tip, run)):\n        return None\n",
      "    if out.returncode != 0:\n        return None\n"),
     ("", ""), "test_delta_classes or test_board_lines"),
    ("lines-text-tip-unlabelled", "review.py",
     'label = "" if row.get("tip_source") != "text" else " (tip from text)"', 'label = ""',
     "test_board_lines_text"),
    ("lines-unknown-commit-unmarked", "review.py",
     '(" (unknown commit)" if known is False else "")', '""', "test_board_lines_unknown"),
    # the door
    ("door-wait-exit-always-zero", "cli_review.py",
     'sys.exit(0 if state == "all-answered" else 1)', "sys.exit(0)", "test_door_wait"),
    ("door-journal-defaults-silently", "cli_review.py",
     '    raise click.UsageError("name the journal', '    return Path("x")\n    raise click.UsageError("name the journal',
     "test_door_needs"),
    ("door-deadline-is-now", "cli_review.py", "timedelta(seconds=timeout)", "timedelta(seconds=0)",
     "test_door_wait_holds"),
    ("door-interval-dropped", "cli_review.py", "interval=interval, seats=_seats(seats))",
     "seats=_seats(seats))", "test_door_wait_holds"),
    ("door-seats-dropped", "cli_review.py", "interval=interval, seats=_seats(seats))",
     "interval=interval, seats=None)", "test_door_wait_named"),
    ("door-board-seats-dropped", "cli_review.py",
     "verdict_board(rows, story, seats=_seats(seats), include_unasked=True)",
     "verdict_board(rows, story, seats=None, include_unasked=True)", "test_door_board_named"),
    ("door-board-drops-unasked", "cli_review.py",
     "verdict_board(rows, story, seats=_seats(seats), include_unasked=True)",
     "verdict_board(rows, story, seats=_seats(seats))", "test_door_board_shows_an_unasked"),
    ("door-board-repo-dropped", "cli_review.py",
     "repo=repo):\n        click.echo(line)\n\n",
     "repo=None):\n        click.echo(line)\n\n", "test_door_board_and_wait_read"),
    ("door-wait-repo-dropped", "cli_review.py",
     "repo=repo):\n        click.echo(line)\n    sys.exit",
     "repo=None):\n        click.echo(line)\n    sys.exit", "test_door_board_and_wait_read"),
]


def _copy(tmp_path: Path) -> Path:
    src = tmp_path / "src"
    shutil.copytree(PACKAGE, src / "ahabase", ignore=shutil.ignore_patterns("__pycache__"))
    return src


def _child(src: Path, selection: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "PYTHONPATH": str(src), "PYTHONDONTWRITEBYTECODE": "1"}
    probe = subprocess.run([sys.executable, "-c", "import ahabase; print(ahabase.__file__)"],
                           env=env, capture_output=True, text=True, encoding="utf-8")
    assert probe.stdout.strip() == str(src / "ahabase" / "__init__.py"), probe
    return subprocess.run([sys.executable, "-m", "pytest", str(SUITE), "-q", "-x",
                           "-p", "no:cacheprovider", "-k", selection],
                          env=env, capture_output=True, text=True, timeout=300, encoding="utf-8")


@pytest.mark.parametrize("mutant", MUTANTS, ids=[m[0] for m in MUTANTS])
def test_mutant_is_killed(tmp_path, mutant):
    _, module, span, replacement, selection = mutant
    src = _copy(tmp_path)
    green = _child(src, selection)
    assert green.returncode == 0, f"positive control red:\n{green.stdout[-2000:]}"
    target = src / "ahabase" / module
    text = target.read_text(encoding="utf-8")
    pairs = zip(span, replacement) if isinstance(span, tuple) else [(span, replacement)]
    for one, into in pairs:
        assert text.count(one) == 1, f"mutant span occurs {text.count(one)} times in {module}"
        text = text.replace(one, into)
    target.write_text(text, encoding="utf-8")
    red = _child(src, selection)
    assert red.returncode == 1, f"mutant survived (rc {red.returncode}):\n{red.stdout[-2000:]}"


def test_harness_reports_a_surviving_mutant(tmp_path):
    """The harness's own red control: an equivalent mutant (a comment edit) survives."""
    src = _copy(tmp_path)
    target = src / "ahabase" / "review.py"
    span = "# superseded = an earlier request to this seat at another commit;"
    text = target.read_text(encoding="utf-8")
    assert text.count(span) == 1
    target.write_text(text.replace(span, "# an equivalent edit"), encoding="utf-8")
    assert _child(src, "test_board_verdict_at_the_commit").returncode == 0

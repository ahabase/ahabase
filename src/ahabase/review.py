"""The review board: each seat's request, its verdict and the tip it names (AHA-0044).

Pure functions over the rows of a chat journal (one JSON object per
line, ``type: chat``), so every reading is testable on a fixture. The
journal is the record of the review rows; the transport that writes it
is not this module's business - this module only reads.

- ``verdict_board``: per review seat, its latest request and the
  verdict that answers it; a request superseded by a later one to the
  same seat at another commit reads as superseded, not open.
- ``board_lines``: the board as text, with the delta from the commit a
  verdict names to the story tip, by class (src / tests / md).
- ``wait_verdicts``: stop at the first changes verdict, when every seat
  answered its latest request, or at the deadline.

Carried from the method's digest as it runs in practice (the board and
the wait behind its ``--verdicts`` hold); the method's other digest
readings - fan-out grouping, the Human's open questions, a seat's
headline - stay there.

Implements: implementation-review-board-blueprint
Blueprint: implementation-review-board-blueprint

Capability: review-board
"""

from __future__ import annotations

import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

# The ask vocabulary: a review with a deadline goes out as needs-action,
# so both kinds ask; a verdict or an approval answers.
ASK_KINDS = frozenset({"needs-action", "review-request"})
VERDICT_KINDS = frozenset({"review-verdict", "approval"})
SHA = re.compile(r"\b[0-9a-f]{40}\b")
_AT_SHORT = re.compile(r"\bat (?:pin |tip )?([0-9a-f]{7,40})\b")
_TIP_SHORT = re.compile(r"(?:tip now|->)\s*([0-9a-f]{7,40})\b", re.I)


def load_journal(path: Path) -> list[dict]:
    """The chat rows of a journal, in file order; a missing file reads empty.

    Capability: review-board

    A line that is not JSON is skipped - a journal is appended by
    writers that may be cut mid-line, and one torn row must not hide
    the rest.
    """
    rows: list[dict] = []
    try:
        text = Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        return rows
    for line in text.splitlines():
        if not line:
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(record, dict) and record.get("type") == "chat":
            rows.append(record)
    return rows


def _chats(messages):
    return [m for m in messages if m.get("type") == "chat"]


def ref(m: dict) -> str:
    """``home-12 (1a2b3c4d)`` - installation, seq and sender seat.

    Capability: review-board
    """
    seat = m.get("from_session")
    return f"{m.get('from')}-{m.get('seq')}" + (f" ({str(seat)[:8]})" if seat else "")


def reply_namespace(reply: dict) -> str:
    """The seq namespace a reply names: the installation it answers.

    Capability: review-board

    Seq numbers are per installation, so a reply pairs with its ask by
    ``(namespace, reply_to_seq)``: the reply's own
    ``reply_to_installation``, or for a bare reply its sender's ``from``.
    """
    return str(reply.get("reply_to_installation") or reply.get("from") or "")


def commit_of(m: dict | None) -> str | None:
    """The commit a message names, or None.

    Capability: review-board

    A valid 40-hex ``tip`` field is the commit the row names - a note
    may quote an old sha from history in its text. Without it the text
    decides: a full sha wins (the newest one for a delta, "A -> B" or
    "tip now B", as a delta names its new tip last); else a short sha
    the row announces as the tip; else the hex after "at".
    """
    if not m:
        return None
    field = str(m.get("tip") or "")
    if SHA.fullmatch(field):
        return field
    text = str(m.get("text") or "")
    full = SHA.findall(text)
    if full:
        return full[-1] if ("->" in text or "tip now" in text.lower()) else full[0]
    announced = _TIP_SHORT.findall(text)
    if announced:
        return announced[-1]
    found = _AT_SHORT.search(text)
    return found.group(1) if found else None


def _announces_tip(m: dict) -> bool:
    text = str(m.get("text") or "").lower()
    return "tip now" in text or "->" in text


def same_commit(a: str | None, b: str | None) -> bool:
    """Two commit names match when one is a prefix of the other.

    Capability: review-board
    """
    if not (a and b):
        return False
    return a.startswith(b) or b.startswith(a)


def story_tip(rows: list[dict], askers: set) -> tuple[str | None, str | None]:
    """The story's tip and where it came from: ``("field"|"text"|None)``.

    Capability: review-board

    An explicit ``tip`` field of an asking seat wins - the newest by
    ``ts``. The text rule is the labelled fallback: a full sha anywhere,
    or a short one only where the row announces the tip ("tip now X",
    "A -> X") - a short sha quoted elsewhere stays out.
    """
    tipped = sorted((m for m in rows if str(m.get("from_session") or "") in askers
                     and SHA.fullmatch(str(m.get("tip") or ""))),
                    key=lambda m: str(m.get("ts") or ""))
    if tipped:
        return str(tipped[-1]["tip"]), "field"
    named = sorted((m for m in rows if str(m.get("from_session") or "") in askers
                    and commit_of(m)
                    and (len(commit_of(m)) == 40 or _announces_tip(m))),
                   key=lambda m: str(m.get("ts") or ""))
    return (commit_of(named[-1]), "text") if named else (None, None)


def _names_older_request(verdict: dict, asked: list[dict], latest: dict) -> bool:
    """True when the verdict's reply target is not the seat's latest request.

    Capability: review-board

    A late verdict of an older round arrives after a newer request and
    would pass the "after the latest ask" test; its own reply target
    says which round it answers. The id (``reply_to_id``) decides first
    when both rows carry one (two asks may share a seq within one
    installation); otherwise the seq, in the namespace the verdict names.
    A verdict naming the latest request, or naming no seq, is not
    affected; one naming a seq without ``reply_to_installation`` that
    matches none of the asks keeps the sender fallback (rows written
    before the field existed).
    """
    rid = verdict.get("reply_to_id")
    if rid and any(m.get("id") for m in asked):
        named = [m for m in asked if m.get("id") and str(m["id"]) == str(rid)]
        if named:
            return named[0] is not latest
    seq = verdict.get("reply_to_seq")
    if seq is None:
        return False
    ns = reply_namespace(verdict)

    def is_target(m: dict) -> bool:
        return str(m.get("seq")) == str(seq) and str(m.get("from") or "") == ns

    if is_target(latest):
        return False
    if any(is_target(m) for m in asked):
        return True
    # an explicit (seq, installation) target none of the seat's asks holds -
    # an earlier round's ask that aged out, or another installation's
    # colliding seq - is not this round's answer
    return bool(verdict.get("reply_to_installation"))


def verdict_board(messages: list[dict], story: str, seats=None,
                  include_unasked: bool = False) -> list[dict]:
    """Per review seat: latest request, its verdict, superseded requests.

    Capability: review-board

    A verdict answers a seat's latest request when it comes from that
    seat after it, or names that request's commit, and its reply target
    is not an earlier request (``_names_older_request``). The latest
    other verdict is kept as ``previous``, so a delta round shows what
    the seat said last time.

    ``seats`` names the round's seats outright - the board holds exactly
    those, and a seat without a visible request (a round routed through
    another instance) reads "asked, silent" until it answers with a
    verdict at or after the story's newest request. ``include_unasked``
    adds every seat that sent a verdict for the story after that request.
    """
    rows = [m for m in _chats(messages) if str(m.get("story") or "") == story]
    requests: dict[str, list[dict]] = {}
    for m in rows:
        if m.get("kind") in ASK_KINDS and m.get("to_session"):
            requests.setdefault(str(m["to_session"])[:8], []).append(m)
    newest_ask = max((str(m.get("ts") or "") for r in requests.values() for m in r),
                     default="")
    named = {str(s)[:8] for s in (seats or ()) if s}
    if named:
        requests = {seat: requests.get(seat, []) for seat in named}
    elif include_unasked:
        for m in rows:
            if m.get("kind") in VERDICT_KINDS and m.get("from_session") \
                    and str(m.get("ts") or "") >= newest_ask:
                requests.setdefault(str(m["from_session"])[:8], [])
    # the story tip: the newest commit the asking seat(s) named in any
    # message of the story - a delta is often announced in a note
    askers = {str(m.get("from_session") or "") for r in requests.values() for m in r}
    story_tip_, tip_source = story_tip(rows, askers)
    board = []
    for seat, asked in sorted(requests.items()):
        asked.sort(key=lambda m: str(m.get("ts") or ""))
        mine = sorted((m for m in rows if m.get("kind") in VERDICT_KINDS
                       and str(m.get("from_session") or "")[:8] == seat),
                      key=lambda m: str(m.get("ts") or ""))
        if not asked:
            answer = next((v for v in reversed(mine)
                           if str(v.get("ts") or "") >= newest_ask), None)
            board.append({"seat": seat, "request": None, "request_commit": None,
                          "superseded": [], "verdict": answer,
                          "state": "verdict" if answer else "asked, silent",
                          "verdict_commit": commit_of(answer) if answer else None,
                          "previous": next((v for v in reversed(mine)
                                            if v is not answer), None),
                          "story_tip": story_tip_, "tip_source": tip_source})
            continue
        latest = asked[-1]
        latest_commit = commit_of(latest)
        # after the latest ask OR at its commit - a later ping for the
        # same commit must not demote the verdict
        answer = next((v for v in reversed(mine)
                       if (str(v.get("ts") or "") >= str(latest.get("ts") or "")
                           or same_commit(commit_of(v), latest_commit))
                       and not _names_older_request(v, asked, latest)), None)
        previous = next((v for v in reversed(mine) if v is not answer), None)
        replied = any(str(m.get("from_session") or "")[:8] == seat
                      and m.get("kind") not in VERDICT_KINDS
                      and (str(m.get("ts") or "") >= str(latest.get("ts") or "")
                           or same_commit(commit_of(m), latest_commit))
                      for m in rows)
        # superseded = an earlier request to this seat at another commit;
        # a sibling at the same commit is not
        superseded = [m for m in asked[:-1] if not same_commit(commit_of(m), latest_commit)]
        state = ("verdict" if answer else
                 "replied, no verdict" if replied else "asked, silent")
        board.append({"seat": seat, "request": latest, "request_commit": latest_commit,
                      "superseded": superseded, "verdict": answer, "state": state,
                      "verdict_commit": commit_of(answer) if answer else None,
                      "previous": previous, "story_tip": story_tip_,
                      "tip_source": tip_source})
    return board


def sha_known(repo, sha: str | None, run=None) -> bool | None:
    """True when the commit exists in the repo, None if unknown.

    Capability: review-board
    """
    if not (repo and sha):
        return None
    run = run or subprocess.run
    out = run(["git", "-C", str(repo), "cat-file", "-e", f"{sha}^{{commit}}"],
              capture_output=True, text=True, encoding="utf-8")
    return out.returncode == 0


def delta_classes(repo, commit: str | None, tip: str | None, run=None) -> dict | None:
    """``commit..tip`` by class - src / tests / md - with the paths; None if unknown.

    Capability: review-board

    Not a boolean: a tests-only delta and a code delta both read "not
    .md-only", and the seat should judge. None - rendered as unknown -
    when the repo lacks either commit: a stale clone must never answer
    "no delta".
    """
    if not (repo and commit and tip):
        return None
    if not (sha_known(repo, commit, run) and sha_known(repo, tip, run)):
        return None
    run = run or subprocess.run
    out = run(["git", "-C", str(repo), "diff", "--name-only", commit, tip],
              capture_output=True, text=True, encoding="utf-8")
    if out.returncode != 0:
        return None
    classes: dict[str, list[str]] = {"src": [], "tests": [], "md": []}
    for f in (x for x in out.stdout.splitlines() if x.strip()):
        key = ("md" if f.endswith(".md") else
               "tests" if "/tests/" in f or f.startswith("tests/") else "src")
        classes[key].append(f)
    return classes


def board_lines(board: list[dict], repo=None, tip: str | None = None, run=None) -> list[str]:
    """The verdict board as text, one line per seat.

    Capability: review-board
    """
    lines = []
    for row in board:
        req = row["request"]
        v = row["verdict"]
        rc = row["request_commit"]
        known = sha_known(repo, rc, run) if rc else None
        head = (f"  {row['seat']}: asked in {ref(req)}" if req else
                f"  {row['seat']}: no request on this instance") + (
            f" at {rc[:8]}" + (" (unknown commit)" if known is False else "") if rc else "")
        tip = tip or row.get("story_tip")
        if v is None:
            prev = row["previous"]
            tail = f" - {row['state']}" + (f" (last: {prev.get('outcome')} in {ref(prev)})"
                                           if prev else "")
        else:
            at = row["verdict_commit"]
            tail = (f" - {v.get('outcome') or 'verdict'} in {ref(v)}"
                    + (f" at {at[:8]}" if at else ""))
            if at and tip and not same_commit(at, tip):
                d = delta_classes(repo, at, tip, run)
                label = "" if row.get("tip_source") != "text" else " (tip from text)"
                tail += (f", since then to {tip[:8]}{label}: unknown (commit not in this repo)"
                         if d is None else
                         f", since then to {tip[:8]}{label}: src {len(d['src'])}, tests "
                         f"{len(d['tests'])}, md {len(d['md'])}")
        if row["superseded"]:
            tail += f" ({len(row['superseded'])} earlier request(s) superseded)"
        lines.append(head + tail)
    return lines


def wait_state(board: list[dict]) -> str | None:
    """``changes`` / ``all-answered`` / None - the reasons the wait stops.

    Capability: review-board
    """
    if any((r["verdict"] or {}).get("outcome") in ("changes", "rejected") for r in board):
        return "changes"
    if board and all(r["verdict"] is not None for r in board):
        return "all-answered"
    return None


def wait_verdicts(load, story: str, until: datetime, interval: float = 30.0,
                  sleep=None, now=None, seats=None) -> tuple[str, list[dict]]:
    """Look at the journal until a changes verdict, all answered, or the deadline.

    Capability: review-board

    The board includes the seats that answered without a visible request
    and the ``seats`` named outright, so the wait sees every verdict
    that reaches this journal.
    """
    import time as _time
    sleep = sleep or _time.sleep
    now = now or (lambda: datetime.now(timezone.utc))
    while True:
        board = verdict_board(load(), story, seats=seats, include_unasked=True)
        state = wait_state(board)
        if state:
            return state, board
        if now() >= until:
            return "deadline", board
        sleep(interval)

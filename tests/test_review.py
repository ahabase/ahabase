"""The review board (AHA-0044 R1, R2): every reading on a fixture journal.

Each test pins one branch of ``ahabase.review`` or of its door; the
mutants in test_review_mutants.py prove each guarantee has a test that
goes red without it.

Capability: review-board
"""

from __future__ import annotations

import json
import subprocess
import threading
import time
from datetime import datetime, timedelta, timezone

from click.testing import CliRunner

from ahabase import review
from ahabase.cli import build_cli
from ahabase.plugins import Registry

A, B = "a" * 40, "b" * 40
AUTHOR, S1, S2 = "author00-0000", "seat1111-0000", "seat2222-0000"


def row(seq, ts, kind="note", frm="home", story="S-1", **fields):
    return {"type": "chat", "seq": seq, "from": frm, "ts": ts, "kind": kind,
            "story": story, "text": fields.pop("text", ""), **fields}


def ask(seq, ts, seat, tip=A, **fields):
    return row(seq, ts, "review-request", from_session=AUTHOR, to_session=seat, tip=tip,
               **fields)


def verdict(seq, ts, seat, outcome="approved", **fields):
    return row(seq, ts, "review-verdict", from_session=seat, outcome=outcome, **fields)


def only(board, seat):
    return next(r for r in board if r["seat"] == seat[:8])


# the journal loader

def test_load_journal_keeps_chat_rows_and_skips_torn_lines(tmp_path):
    path = tmp_path / "j.jsonl"
    path.write_text("\n".join([json.dumps(row(1, "t1")), '{"type": "chat", "seq"',
                               json.dumps({"type": "presence"}), "", "[1]",
                               json.dumps(row(2, "t2", text="č"))]) + "\n", encoding="utf-8")
    assert [m["seq"] for m in review.load_journal(path)] == [1, 2]
    assert review.load_journal(path)[1]["text"] == "č"


def test_load_journal_missing_file_reads_empty(tmp_path):
    assert review.load_journal(tmp_path / "none.jsonl") == []


# the commit a row names

def test_commit_of_tip_field_wins_over_text():
    assert review.commit_of({"tip": A, "text": f"at {B}"}) == A


def test_commit_of_invalid_tip_field_falls_to_text():
    assert review.commit_of({"tip": "abc", "text": f"see {B}"}) == B


def test_commit_of_full_sha_first_unless_a_delta():
    assert review.commit_of({"text": f"{A} then {B}"}) == A
    assert review.commit_of({"text": f"{A} -> {B}"}) == B
    assert review.commit_of({"text": f"was {A}, tip now {B}"}) == B


def test_commit_of_announced_short_then_at_short():
    assert review.commit_of({"text": "at 1234567, tip now abcdef1"}) == "abcdef1"
    assert review.commit_of({"text": "reviewed at pin 1234567"}) == "1234567"
    assert review.commit_of({"text": "no commit here"}) is None
    assert review.commit_of(None) is None


def test_same_commit_is_prefix_either_way():
    assert review.same_commit(A, A[:8]) and review.same_commit(A[:8], A)
    assert not review.same_commit(A, B)
    assert not review.same_commit(None, A)


def test_ref_names_installation_seq_and_seat():
    assert review.ref({"from": "home", "seq": 7, "from_session": S1}) == "home-7 (seat1111)"
    assert review.ref({"from": "home", "seq": 7}) == "home-7"


def test_reply_namespace_prefers_the_named_installation():
    assert review.reply_namespace({"reply_to_installation": "work", "from": "home"}) == "work"
    assert review.reply_namespace({"from": "home"}) == "home"


# the story tip

def test_story_tip_field_wins_newest_by_ts():
    rows = [ask(1, "t1", S1, tip=A), row(2, "t2", from_session=AUTHOR, tip=B),
            row(3, "t3", from_session=S1, tip=A)]
    assert review.story_tip(rows, {AUTHOR}) == (B, "field")


def test_story_tip_text_fallback_keeps_unannounced_short_out():
    rows = [row(1, "t1", from_session=AUTHOR, text="tip now abcdef1"),
            row(2, "t2", from_session=AUTHOR, text="reviewed at 1234567")]
    assert review.story_tip(rows, {AUTHOR}) == ("abcdef1", "text")
    assert review.story_tip([], {AUTHOR}) == (None, None)


def test_story_tip_arrow_announces_a_short_sha():
    rows = [row(1, "t1", from_session=AUTHOR, text="the delta abcdef1 -> 1234567 is up")]
    assert review.story_tip(rows, {AUTHOR}) == ("1234567", "text")


# the board

def test_board_verdict_after_the_latest_request():
    board = review.verdict_board([ask(1, "t1", S1), verdict(2, "t2", S1)], "S-1")
    r = only(board, S1)
    assert r["state"] == "verdict" and r["verdict"]["seq"] == 2
    assert r["request_commit"] == A and r["story_tip"] == A and r["tip_source"] == "field"


def test_board_other_story_rows_are_out():
    board = review.verdict_board([ask(1, "t1", S1, story="S-2")], "S-1")
    assert board == []


def test_board_verdict_at_the_commit_survives_a_later_ping():
    rows = [ask(1, "t1", S1), verdict(2, "t2", S1, tip=A), ask(3, "t3", S1)]
    r = only(review.verdict_board(rows, "S-1"), S1)
    assert r["state"] == "verdict" and r["superseded"] == []


def test_board_old_verdict_does_not_answer_a_new_commit():
    rows = [ask(1, "t1", S1), verdict(2, "t2", S1, tip=A), ask(3, "t3", S1, tip=B)]
    r = only(review.verdict_board(rows, "S-1"), S1)
    assert r["state"] == "asked, silent" and r["previous"]["seq"] == 2
    assert [m["seq"] for m in r["superseded"]] == [1]


def test_board_late_verdict_naming_the_older_request_by_seq():
    rows = [ask(1, "t1", S1), ask(3, "t3", S1, tip=B), verdict(4, "t4", S1, reply_to_seq=1)]
    assert only(review.verdict_board(rows, "S-1"), S1)["state"] == "asked, silent"
    rows[-1]["reply_to_seq"] = 3
    assert only(review.verdict_board(rows, "S-1"), S1)["state"] == "verdict"


def test_board_reply_id_decides_before_the_seq():
    rows = [ask(1, "t1", S1, id="old"), ask(1, "t3", S1, tip=B, id="new"),
            verdict(4, "t4", S1, reply_to_seq=1, reply_to_id="old")]
    assert only(review.verdict_board(rows, "S-1"), S1)["state"] == "asked, silent"
    rows[-1]["reply_to_id"] = "new"
    assert only(review.verdict_board(rows, "S-1"), S1)["state"] == "verdict"


def test_board_unmatched_seq_with_installation_is_not_this_round():
    rows = [ask(5, "t1", S1), verdict(6, "t2", S1, reply_to_seq=99,
                                      reply_to_installation="work")]
    assert only(review.verdict_board(rows, "S-1"), S1)["state"] == "asked, silent"
    del rows[-1]["reply_to_installation"]
    assert only(review.verdict_board(rows, "S-1"), S1)["state"] == "verdict"


def test_board_replied_without_a_verdict():
    rows = [ask(1, "t1", S1), row(2, "t2", from_session=S1, text="looking")]
    assert only(review.verdict_board(rows, "S-1"), S1)["state"] == "replied, no verdict"


def test_board_named_seats_replace_the_set():
    rows = [ask(1, "t1", S1), ask(2, "t2", S2)]
    board = review.verdict_board(rows, "S-1", seats=[S2])
    assert [r["seat"] for r in board] == [S2[:8]]


def test_board_named_seat_without_request_answers_after_the_newest_ask():
    rows = [verdict(1, "t0", S2), ask(2, "t1", S1)]
    r = only(review.verdict_board(rows, "S-1", seats=[S1, S2]), S2)
    assert r["request"] is None and r["state"] == "asked, silent"
    rows.append(verdict(3, "t2", S2))
    r = only(review.verdict_board(rows, "S-1", seats=[S1, S2]), S2)
    assert r["state"] == "verdict" and r["verdict"]["seq"] == 3 and r["previous"]["seq"] == 1


def test_board_named_seat_verdict_between_two_asks_is_not_this_round():
    rows = [ask(1, "t1", S1), verdict(2, "t2", S2), ask(3, "t3", S1)]
    r = only(review.verdict_board(rows, "S-1", seats=[S1, S2]), S2)
    assert r["state"] == "asked, silent" and r["previous"]["seq"] == 2


def test_board_include_unasked_adds_late_verdict_senders():
    rows = [verdict(1, "t0", S2), ask(2, "t1", S1)]
    assert [r["seat"] for r in review.verdict_board(rows, "S-1", include_unasked=True)] \
        == [S1[:8]]
    rows.append(verdict(3, "t2", S2))
    assert [r["seat"] for r in review.verdict_board(rows, "S-1", include_unasked=True)] \
        == [S1[:8], S2[:8]]
    assert [r["seat"] for r in review.verdict_board(rows, "S-1")] == [S1[:8]]


# the wait

def test_wait_state_changes_then_all_answered():
    rows = [ask(1, "t1", S1), ask(2, "t1", S2), verdict(3, "t2", S1)]
    assert review.wait_state(review.verdict_board(rows, "S-1")) is None
    rows.append(verdict(4, "t3", S2))
    assert review.wait_state(review.verdict_board(rows, "S-1")) == "all-answered"
    rows[-1]["outcome"] = "changes"
    assert review.wait_state(review.verdict_board(rows, "S-1")) == "changes"
    rows[-1]["outcome"] = "rejected"
    assert review.wait_state(review.verdict_board(rows, "S-1")) == "changes"
    assert review.wait_state([]) is None


def test_wait_verdicts_stops_at_the_deadline_and_at_the_answer():
    start = datetime(2027, 1, 1, tzinfo=timezone.utc)
    clock = [start]
    rows = [ask(1, "t1", S1)]

    def sleep(seconds):
        clock[0] += timedelta(seconds=seconds)
        if clock[0] >= start + timedelta(seconds=4):
            rows.append(verdict(2, "t2", S1))

    state, _ = review.wait_verdicts(lambda: rows, "S-1", start + timedelta(seconds=2),
                                    interval=1, sleep=sleep, now=lambda: clock[0])
    assert state == "deadline"
    state, board = review.wait_verdicts(lambda: rows, "S-1", start + timedelta(seconds=60),
                                        interval=1, sleep=sleep, now=lambda: clock[0])
    assert state == "all-answered" and board[0]["verdict"]["seq"] == 2


def test_wait_verdicts_sees_an_unasked_changes_verdict():
    start = datetime(2027, 1, 1, tzinfo=timezone.utc)
    rows = [ask(1, "t1", S1), verdict(2, "t2", S2, outcome="changes")]
    state, board = review.wait_verdicts(lambda: rows, "S-1", start, interval=1,
                                        sleep=lambda s: None, now=lambda: start)
    assert state == "changes" and [r["seat"] for r in board] == [S1[:8], S2[:8]]


# the delta and the lines

def _repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*args):
        return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t",
                               "-c", "user.email=t@example.invalid", *args],
                              capture_output=True, text=True, encoding="utf-8",
                              check=True).stdout.strip()

    git("init", "-q")
    (repo / "a.py").write_text("1\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "one")
    first = git("rev-parse", "HEAD")
    (repo / "tests").mkdir()
    (repo / "tests" / "t.py").write_text("1\n", encoding="utf-8")
    (repo / "a.py").write_text("2\n", encoding="utf-8")
    (repo / "n.md").write_text("x\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "two")
    return repo, first, git("rev-parse", "HEAD")


def test_delta_classes_by_class_and_unknown_commit(tmp_path):
    repo, first, second = _repo(tmp_path)
    assert review.delta_classes(repo, first, second) == {
        "src": ["a.py"], "tests": ["tests/t.py"], "md": ["n.md"]}
    assert review.delta_classes(repo, A, second) is None
    assert review.delta_classes(None, first, second) is None
    assert review.sha_known(repo, first) is True and review.sha_known(repo, A) is False


def test_board_lines_render_the_delta_and_superseded(tmp_path):
    repo, first, second = _repo(tmp_path)
    rows = [ask(1, "t1", S1, tip=A), ask(2, "t2", S1, tip=first),
            verdict(3, "t3", S1, tip=first), row(4, "t4", from_session=AUTHOR, tip=second)]
    [line] = review.board_lines(review.verdict_board(rows, "S-1"), repo=repo)
    assert line == (f"  seat1111: asked in home-2 (author00) at {first[:8]} - approved in "
                    f"home-3 (seat1111) at {first[:8]}, since then to {second[:8]}: src 1, "
                    f"tests 1, md 1 (1 earlier request(s) superseded)")


def test_board_lines_unknown_commit_and_silent_seat(tmp_path):
    repo, _, _ = _repo(tmp_path)
    rows = [ask(1, "t1", S1, tip=A), verdict(2, "t0", S1, outcome="changes", tip=B)]
    [line] = review.board_lines(review.verdict_board(rows, "S-1"), repo=repo)
    assert line == (f"  seat1111: asked in home-1 (author00) at {A[:8]} (unknown commit)"
                    f" - asked, silent (last: changes in home-2 (seat1111))")


def test_board_lines_text_tip_is_labelled_and_missing_repo_is_unknown():
    rows = [row(1, "t1", "review-request", from_session=AUTHOR, to_session=S1,
                text=f"review at {A}"),
            verdict(2, "t2", S1, tip=A),
            row(3, "t3", from_session=AUTHOR, text=f"{A} -> {B}")]
    [line] = review.board_lines(review.verdict_board(rows, "S-1"))
    assert line.endswith(f"since then to {B[:8]} (tip from text): unknown "
                         f"(commit not in this repo)")


# the door

def _cli(args, tmp_path, rows):
    journal = tmp_path / "j.jsonl"
    journal.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return CliRunner().invoke(build_cli(Registry()),
                              ["review", *args, "--journal", str(journal)])


def test_door_board_prints_the_state_and_lines(tmp_path):
    out = _cli(["board", "--story", "S-1"], tmp_path, [ask(1, "t1", S1), verdict(2, "t2", S1)])
    assert out.exit_code == 0
    assert out.output.splitlines()[0] == "board S-1: all-answered"
    assert "approved in home-2 (seat1111)" in out.output
    out = _cli(["board", "--story", "S-9"], tmp_path, [])
    assert out.exit_code == 0 and out.output == "board S-9: no review rows\n"


def test_door_wait_exit_codes(tmp_path):
    done = [ask(1, "t1", S1), verdict(2, "t2", S1)]
    out = _cli(["wait", "--story", "S-1", "--timeout", "0"], tmp_path, done)
    assert out.exit_code == 0 and out.output.startswith("wait S-1: all-answered\n")
    out = _cli(["wait", "--story", "S-1", "--timeout", "0"], tmp_path, done[:1])
    assert out.exit_code == 1 and out.output.startswith("wait S-1: deadline\n")
    done[1]["outcome"] = "changes"
    out = _cli(["wait", "--story", "S-1", "--timeout", "0", "--seats", S1[:8]], tmp_path, done)
    assert out.exit_code == 1 and out.output.startswith("wait S-1: changes\n")


def test_door_wait_named_seats_hold_until_each_answers(tmp_path):
    done = [ask(1, "t1", S1), verdict(2, "t2", S1)]
    out = _cli(["wait", "--story", "S-1", "--timeout", "0"], tmp_path, done)
    assert out.exit_code == 0
    out = _cli(["wait", "--story", "S-1", "--timeout", "0", "--seats",
                f"{S1[:8]},{S2[:8]}"], tmp_path, done)
    assert out.exit_code == 1 and out.output.startswith("wait S-1: deadline\n")
    assert "  seat2222: no request on this instance - asked, silent" in out.output


def test_door_board_named_seats(tmp_path):
    out = _cli(["board", "--story", "S-1", "--seats", S2[:8]], tmp_path,
               [ask(1, "t1", S1), ask(2, "t1", S2)])
    assert out.exit_code == 0
    assert [x.split(":")[0] for x in out.output.splitlines()[1:]] == ["  seat2222"]


def test_door_board_shows_an_unasked_verdict_sender(tmp_path):
    out = _cli(["board", "--story", "S-1"], tmp_path, [ask(1, "t1", S1), verdict(2, "t2", S2)])
    assert out.exit_code == 0
    assert "  seat2222: no request on this instance - approved in home-2 (seat2222)" \
        in out.output


def test_door_board_and_wait_read_the_delta_in_the_named_repo(tmp_path):
    repo, first, second = _repo(tmp_path)
    rows = [ask(1, "t1", S1, tip=first), verdict(2, "t2", S1, tip=first),
            row(3, "t3", from_session=AUTHOR, tip=second)]
    delta = f"since then to {second[:8]}: src 1, tests 1, md 1"
    out = _cli(["board", "--story", "S-1", "--repo", str(repo)], tmp_path, rows)
    assert out.exit_code == 0 and delta in out.output
    out = _cli(["wait", "--story", "S-1", "--timeout", "0", "--repo", str(repo)], tmp_path, rows)
    assert out.exit_code == 0 and delta in out.output


def test_door_wait_holds_until_the_answer_lands(tmp_path):
    journal = tmp_path / "j.jsonl"
    journal.write_text(json.dumps(ask(1, "t1", S1)) + "\n", encoding="utf-8")

    def answer():
        with journal.open("a", encoding="utf-8") as f:
            f.write(json.dumps(verdict(2, "t2", S1)) + "\n")

    timer = threading.Timer(0.4, answer)
    start = time.monotonic()
    timer.start()
    try:
        out = CliRunner().invoke(build_cli(Registry()), [
            "review", "wait", "--story", "S-1", "--journal", str(journal),
            "--timeout", "10", "--interval", "0.05"])
    finally:
        timer.cancel()
    elapsed = time.monotonic() - start
    assert out.exit_code == 0 and out.output.startswith("wait S-1: all-answered\n")
    assert 0.3 < elapsed < 5, elapsed


def test_door_needs_a_journal_or_an_epic(tmp_path):
    out = CliRunner().invoke(build_cli(Registry()), ["review", "board", "--story", "S-1"])
    assert out.exit_code == 2 and "--journal PATH, or --epic EPIC" in out.output


def test_door_epic_reads_its_data_directory(tmp_path):
    from ahabase.config import get_data_dir

    journal = get_data_dir(epic="demo") / "collab-chat.jsonl"
    journal.write_text(json.dumps(ask(1, "t1", S1)) + "\n", encoding="utf-8")
    out = CliRunner().invoke(build_cli(Registry()),
                             ["review", "board", "--story", "S-1", "--epic", "demo"])
    assert out.exit_code == 0 and "board S-1: open" in out.output

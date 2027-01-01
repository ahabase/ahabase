"""The completion as the release path (AHA-0046).

A scratch Epic that declares ``**Release:** true`` and ``**GitHubAccount:**``,
with a local bare repository behind a GitHub-looking ``origin`` URL (git's
``insteadOf`` rewrites it) and a recording ``gh`` first on PATH: the
completion's main-tree commit passes a story guard (R1), the release tag
is the Epic's version, annotated, on the main tip (R2), the branch and the
tag reach ``origin``, the hosted release is published by a ``gh`` that sees
no ambient token, the story branch leaves ``origin`` (R3), and the mark
commit carries the regenerated projections (R4). Each precondition refuses
before any write; a failed tag push or release is completed by a re-run.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from ahabase import story
from ahabase.epic import load

from test_grid4d import IDENTITY, _write
from test_story import _branches, _git, _tags, repo  # noqa: F401 - the scratch-Epic fixture
from test_story_tests_mutants import _child, _copy

SUITE = Path(__file__)
URL = "https://github.com/demo/demo.git"
TAG = "v0.0002.0.0000.00"

# a gh that records each call (its arguments and whether an ambient token
# reached it) and keeps the releases it created as files
FAKE_GH = '''
import json, os, sys
state = os.environ["FAKE_GH_DIR"]
args = sys.argv[1:]
with open(os.path.join(state, "calls.jsonl"), "a", encoding="utf-8") as log:
    log.write(json.dumps({"args": args, "token": [k for k in ("GH_TOKEN", "GITHUB_TOKEN",
        "GH_ENTERPRISE_TOKEN", "GITHUB_ENTERPRISE_TOKEN") if k in os.environ]}) + "\\n")
if args[:2] == ["api", "user"]:
    print(os.environ.get("FAKE_GH_LOGIN", "demo-owner"))
    sys.exit(0)
if args[:2] == ["release", "view"]:
    sys.exit(0 if os.path.exists(os.path.join(state, "release-" + args[2])) else 1)
if args[:2] == ["release", "create"]:
    if os.path.exists(os.path.join(state, "fail-create")):
        print("HTTP 502: the release service is down", file=sys.stderr)
        sys.exit(1)
    notes = open(args[args.index("--notes-file") + 1], encoding="utf-8").read()
    with open(os.path.join(state, "release-" + args[2]), "w", encoding="utf-8") as out:
        json.dump({"args": args, "notes": notes}, out)
    sys.exit(0)
sys.exit(2)
'''

# the main tree's story guard: a direct main-tree commit needs a chore: or
# wiki: first line; worktrees and merges commit freely
GUARD = """#!/bin/sh
[ "$(git rev-parse --git-dir)" = "$(git rev-parse --git-common-dir)" ] || exit 0
[ -f "$(git rev-parse --git-dir)/MERGE_HEAD" ] && exit 0
head -n 1 "$1" | grep -Eq '^(chore|wiki):' && exit 0
echo "the main tree accepts chore: or wiki: commits only" >&2
exit 1
"""


def _out(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8").stdout.strip()


@pytest.fixture
def released(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The scratch Epic declaring releases, its origin and the recording gh."""
    _write(repo / "_grid4d/story/DEMO.md",
           IDENTITY.replace("**StoryPrefix:** DEMO-\n",
                            "**StoryPrefix:** DEMO-\n**Release:** true\n"
                            "**GitHubAccount:** demo-owner\n"))
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "chore: the Epic releases")
    origin = tmp_path / "origin.git"
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    _git(repo, "remote", "add", "origin", URL)
    _git(repo, "config", f"url.{origin.as_uri()}.insteadOf", URL)
    _git(repo, "push", "-q", "origin", "main")
    state = tmp_path / "gh-state"
    state.mkdir()
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    script = bin_dir / "fake_gh.py"
    script.write_text(FAKE_GH, encoding="utf-8")
    if sys.platform == "win32":
        (bin_dir / "gh.cmd").write_text(f'@"{sys.executable}" "{script}" %*\r\n', encoding="utf-8")
    else:
        gh = bin_dir / "gh"
        gh.write_text(f"#!{sys.executable}\nimport runpy\nrunpy.run_path({str(script)!r}, "
                      f"run_name='__main__')\n", encoding="utf-8")
        gh.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("FAKE_GH_DIR", str(state))
    monkeypatch.setenv("GH_TOKEN", "ambient-token-must-not-reach-gh")
    monkeypatch.setenv("GITHUB_TOKEN", "ambient-token-must-not-reach-gh")
    return repo


def _origin(repo: Path) -> Path:
    return Path(repo.parent / "origin.git")


def _calls(repo: Path) -> list[dict]:
    log = repo.parent / "gh-state" / "calls.jsonl"
    if not log.is_file():
        return []
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]


def _releases(repo: Path) -> list[Path]:
    return sorted((repo.parent / "gh-state").glob("release-*"))


def _pushed_story(repo: Path) -> str:
    """Mint DEMO-0002 and push its branch, the way a story reaches its CI."""
    minted = story.create(load(repo), "first story")
    worktree = repo.parent / "_worktrees" / repo.name / minted.name
    _git(worktree, "push", "-q", "-u", "origin", _out(worktree, "branch", "--show-current"))
    return minted.name


# --- R2 and R3: the release ----------------------------------------------------

def test_release_tags_pushes_publishes_and_removes_the_pushed_branch(released: Path) -> None:
    name = _pushed_story(released)
    branch = f"feature/{name}-first-story"
    story.complete(load(released), name)
    origin = _origin(released)
    main = _out(released, "rev-parse", "main")
    assert _out(origin, "rev-parse", "main") == main
    assert _out(origin, "cat-file", "-t", TAG) == "tag"
    assert _out(origin, "rev-parse", f"{TAG}^{{commit}}") == main  # the main tip the completion left
    assert _out(origin, "tag", "-l", "--format=%(contents:subject)", TAG) == "Release DEMO-0002"
    assert _tags(released) == [TAG]  # no v<STORY> beside the release tag
    assert _out(origin, "branch", "--list", branch) == ""
    assert branch not in _branches(released)
    assert not (released.parent / "_worktrees" / released.name / name).exists()
    calls = _calls(released)
    assert [c["args"][:2] for c in calls] == [["api", "user"], ["release", "view"], ["release", "create"]]
    assert all(c["token"] == [] for c in calls), calls
    [release] = _releases(released)
    record = json.loads(release.read_text(encoding="utf-8"))
    args = record["args"]
    assert args[:3] == ["release", "create", TAG]
    assert args[args.index("--repo") + 1] == "demo/demo"
    assert args[args.index("--title") + 1] == TAG
    summary = next(line[2:] for line in (released / "_grid4d/story" / f"{name}.md")
                   .read_text(encoding="utf-8").splitlines() if line.startswith("> "))
    assert record["notes"] == f"## {TAG}\n\n**Story:** DEMO-0002\n\n{summary}"


def test_an_epic_without_the_declaration_keeps_the_local_lifecycle(repo: Path) -> None:
    name = story.create(load(repo), "first story").name
    story.complete(load(repo), name)
    assert _tags(repo) == ["vDEMO-0002"]


@pytest.mark.parametrize("url", ["https://demo-owner:SECRETPW@example.test/demo.git",
                                 "ssh://demo-owner:SECRETPW@example.test/demo.git",
                                 "demo-owner:SECRETPW@example.test:demo.git",
                                 "https://demo-owner:SECRET PW@example.test/demo.git"])
def test_a_non_github_refusal_names_the_remote_without_its_credential(released: Path,
                                                                     url: str) -> None:
    name = story.create(load(released), "first story").name
    _git(released, "remote", "set-url", "origin", url)
    with pytest.raises(story.StoryError) as refusal:
        story.complete(load(released), name)
    assert "names no GitHub repository" in str(refusal.value)
    assert "example.test" in str(refusal.value)
    assert "SECRET" not in str(refusal.value) and "demo-owner" not in str(refusal.value)


def test_a_name_outside_the_epics_series_has_no_release_version(released: Path) -> None:
    for name in ("DEMO-004X", "OTHER-0007", "DEMO-", "DEMO-00\u00b2", "DEMO-\u0660\u0660\u0664\u0666"):
        with pytest.raises(story.StoryError, match="no release version"):
            story.release_tag(load(released), name)
    assert story.release_tag(load(released), "DEMO-0046") == "v0.0046.0.0000.00"


@pytest.mark.parametrize("value, window", [("1", 1), ("7", 7), ("\u00b2", 2), ("\u0663", 2),
                                           ("two", 2), ("+3", 2), ("-1", 2)])
def test_the_window_reads_ascii_digits_only(released: Path, value: str, window: int) -> None:
    identity = released / "_grid4d/story/DEMO.md"
    text = identity.read_text(encoding="utf-8")
    identity.write_text(re.sub(r"\*\*StoryHistoryKeep:\*\* \S+", f"**StoryHistoryKeep:** {value}", text)
                        if "**StoryHistoryKeep:**" in text else
                        text.replace("**StoryPrefix:** DEMO-\n",
                                     f"**StoryPrefix:** DEMO-\n**StoryHistoryKeep:** {value}\n"),
                        encoding="utf-8")
    assert story.history_keep(load(released)) == window


@pytest.mark.parametrize("case", ["no_origin", "not_github", "no_gh", "another_account",
                                  "tag_of_another_story", "lightweight_tag"])
def test_each_precondition_refuses_before_any_write(released: Path, case: str,
                                                    monkeypatch: pytest.MonkeyPatch) -> None:
    name = story.create(load(released), "first story").name
    worktree = released.parent / "_worktrees" / released.name / name
    if case == "no_origin":
        _git(released, "remote", "remove", "origin")
    elif case == "not_github":
        _git(released, "remote", "set-url", "origin", "https://example.test/demo.git")
    elif case == "no_gh":
        which = story.shutil.which
        monkeypatch.setattr(story.shutil, "which", lambda cmd: None if cmd == "gh" else which(cmd))
    elif case == "another_account":
        monkeypatch.setenv("FAKE_GH_LOGIN", "someone-else")
    elif case == "tag_of_another_story":
        _git(released, "tag", "-a", TAG, "-m", "Release DEMO-0009")
    else:
        _git(released, "tag", TAG)
    heads = (_out(released, "rev-parse", "main"), _out(worktree, "rev-parse", "HEAD"))
    tags = _tags(released)
    with pytest.raises(story.StoryError) as refusal:
        story.complete(load(released), name)
    expected = {"no_origin": "no 'origin' remote", "not_github": "names no GitHub repository",
                "no_gh": "gh is not on PATH", "another_account": "someone-else",
                "tag_of_another_story": "'Release DEMO-0009'",
                "lightweight_tag": "a lightweight tag"}[case]
    assert expected in str(refusal.value)
    assert (_out(released, "rev-parse", "main"), _out(worktree, "rev-parse", "HEAD")) == heads
    assert _tags(released) == tags
    assert "**Status:** in_progress" in (worktree / "_grid4d/story" / f"{name}.md").read_text(
        encoding="utf-8")
    assert not _releases(released)


def test_a_failed_tag_push_removes_the_local_tag_and_a_rerun_completes(released: Path) -> None:
    hook = _origin(released) / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\nwhile read old new ref; do case $ref in refs/tags/*) "
                    "echo 'tags are refused' >&2; exit 1;; esac; done\nexit 0\n", encoding="utf-8")
    hook.chmod(0o755)
    name = story.create(load(released), "first story").name
    with pytest.raises(story.StoryError) as refusal:
        story.complete(load(released), name)
    assert f"the local tag {TAG} is removed" in str(refusal.value)
    assert _tags(released) == []
    assert (released.parent / "_worktrees" / released.name / name).is_dir()
    hook.unlink()
    story.complete(load(released), name)
    assert _out(_origin(released), "tag", "-l", "--format=%(contents:subject)", TAG) == "Release DEMO-0002"
    assert len(_releases(released)) == 1


def test_a_refused_branch_delete_leaves_the_worktree_and_a_rerun_completes(released: Path) -> None:
    hook = _origin(released) / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\nwhile read old new ref; do case $new in 0000000000000000000000000000000000000000) "
                    "echo 'deletes are refused' >&2; exit 1;; esac; done\nexit 0\n", encoding="utf-8")
    hook.chmod(0o755)
    name = story.create(load(released), "first story").name
    worktree = released.parent / "_worktrees" / released.name / name
    branch = _out(worktree, "branch", "--show-current")
    _git(worktree, "push", "-q", "-u", "origin", branch)
    with pytest.raises(story.StoryError) as refusal:
        story.complete(load(released), name)
    assert f"re-run complete {name}" in str(refusal.value)
    assert worktree.is_dir()
    assert _out(_origin(released), "tag", "-l", "--format=%(contents:subject)", TAG) == "Release DEMO-0002"
    hook.unlink()
    story.complete(load(released), name)
    assert not worktree.exists()
    assert _out(released, "branch", "--list", branch) == ""
    assert _out(_origin(released), "branch", "--list", branch) == ""
    assert len(_releases(released)) == 1


def test_a_failed_release_and_its_rerun_end_in_one_release(released: Path) -> None:
    state = released.parent / "gh-state"
    (state / "fail-create").write_text("", encoding="utf-8")
    name = story.create(load(released), "first story").name
    with pytest.raises(story.StoryError) as refusal:
        story.complete(load(released), name)
    assert "HTTP 502" in str(refusal.value) and "re-run complete DEMO-0002" in str(refusal.value)
    tag_object = _out(released, "rev-parse", TAG)
    assert _out(_origin(released), "rev-parse", TAG) == tag_object
    assert (released.parent / "_worktrees" / released.name / name).is_dir()
    (state / "fail-create").unlink()
    story.complete(load(released), name)
    assert _out(released, "rev-parse", TAG) == tag_object  # the re-run keeps the tag
    assert len(_releases(released)) == 1
    story_calls = [c["args"][:2] for c in _calls(released)]
    assert story_calls.count(["release", "create"]) == 2  # the failed one and the one that landed


def test_a_release_that_exists_is_not_created_again(released: Path) -> None:
    state = released.parent / "gh-state"
    (state / f"release-{TAG}").write_text("{}", encoding="utf-8")
    story.complete(load(released), story.create(load(released), "first story").name)
    assert ["release", "create"] not in [c["args"][:2] for c in _calls(released)]


# --- R1: the main-tree commit passes a story guard ------------------------------

@pytest.mark.skipif(sys.platform == "win32", reason="the guard fixture is a POSIX shell hook")
def test_the_archive_commit_passes_a_main_tree_story_guard(repo: Path) -> None:
    _write(repo / "_grid4d/story/DEMO.md",
           IDENTITY.replace("**StoryPrefix:** DEMO-\n",
                            "**StoryPrefix:** DEMO-\n**StoryHistoryKeep:** 1\n"))
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "chore: declare the window")
    hook = Path(_out(repo, "rev-parse", "--git-common-dir"))
    hook = (hook if hook.is_absolute() else repo / hook) / "hooks" / "commit-msg"
    hook.write_text(GUARD, encoding="utf-8")
    hook.chmod(0o755)
    story.complete(load(repo), story.create(load(repo), "first story").name)   # DEMO-0002
    story.complete(load(repo), story.create(load(repo), "second story").name)  # DEMO-0003
    assert _out(repo, "log", "-1", "--format=%s") == \
        "chore: archive beyond the history window (DEMO-0003 complete)"
    assert (repo / "_grid4d/story/history/DEMO-0002.md").is_file()


# --- R4: the completion leaves every projection current -------------------------

HISTORY_DOC = """# demo Decision History

> Every answered ask.

<!-- decision-history:begin -->
<!-- decision-history:end -->
"""


def test_the_mark_commit_carries_the_regenerated_projections(repo: Path) -> None:
    from ahabase import projection
    _write(repo / "_grid4d/implementation/implementation-demo-decision-history.md", HISTORY_DOC)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "chore: the decision history")
    found, _ = projection.scopes(load(repo))
    assert [label for _, _, _, label in found] == ["decision history"]
    stale = [path for path, current, wanted, _ in found if current != wanted]
    assert stale  # the empty markers are stale until the first regeneration
    name = story.create(load(repo), "first story").name
    story.complete(load(repo), name)
    found, findings = projection.scopes(load(repo))
    assert findings == [] and all(current == wanted for _, current, wanted, _ in found)
    # the regenerated projection rode the story's mark commit, not a commit of its own on main
    touched = _out(repo, "log", "-1", "--no-merges", "--format=%s", "--",
                   stale[0].relative_to(repo).as_posix())
    assert touched == f"{name}(chore): mark completed"


def test_a_projection_finding_refuses_before_any_write(repo: Path) -> None:
    _write(repo / "_grid4d/implementation/implementation-demo-decision-history.md",
           HISTORY_DOC + "<!-- decision-history:begin -->\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "chore: the unbalanced history")
    name = story.create(load(repo), "first story").name
    worktree = repo.parent / "_worktrees" / repo.name / name
    heads = (_out(repo, "rev-parse", "main"), _out(worktree, "rev-parse", "HEAD"))
    with pytest.raises(story.StoryError) as refusal:
        story.complete(load(repo), name)
    assert "decision history:" in str(refusal.value) and "unbalanced" in str(refusal.value)
    assert (_out(repo, "rev-parse", "main"), _out(worktree, "rev-parse", "HEAD")) == heads
    assert _tags(repo) == []


# --- the mutants ----------------------------------------------------------------

# (id, [(span, replacement), ...], -k selection) - each span occurs once in story.py
RELEASE_MUTANTS = [
    ("r1_archive_message_story_prefixed",
     [('f"chore: archive beyond the history window ({story} complete)"',
       'f"{story}(chore): archive beyond the history window"')],
     "test_the_archive_commit_passes_a_main_tree_story_guard"),
    ("r2_lightweight_release_tag",
     [('_git(root, "tag", "-a", tag, "-m", f"Release {story}")', '_git(root, "tag", tag)')],
     "test_release_tags_pushes"),
    ("r2_story_tag_kept_beside_the_release",
     [("        if release is None and not _git(worktree", "        if not _git(worktree")],
     "test_release_tags_pushes"),
    ("r2_foreign_tag_accepted", [('        if message != f"Release {story}":\n', "        if False:\n")],
     "tag_of_another_story or lightweight_tag"),
    ("r3_main_not_pushed", [('    _git(root, "push", "origin", main)\n', "")], "test_release_tags_pushes"),
    ("r3_token_reaches_gh",
     [("if key not in GH_TOKEN_VARIABLES}", "if True}")], "test_release_tags_pushes"),
    ("r1_window_any_digit",
     [('    if not value or not re.fullmatch(r"[0-9]+", value):', "    if not value or not value.isdigit():")],
     "window_reads_ascii"),
    ("r3_refusal_echoes_the_credential",
     [("({_without_userinfo(url)})", "({url})")], "without_its_credential"),
    ("r2_foreign_name_numbered",
     [('    if not story.startswith(f"{epic.story_prefix}-") or not re.fullmatch(r"[0-9]+", number):\n',
       "    if False:\n")], "outside_the_epics_series"),
    ("r3_account_unchecked", [("    if account:\n", "    if False:\n")], "another_account"),
    ("r3_failed_push_keeps_the_tag", [('        _git(root, "tag", "-d", tag)\n', "")],
     "test_a_failed_tag_push"),
    ("r3_existing_release_created_again",
     [('"release", "view", tag, "--repo", release.repo).returncode == 0',
       '"release", "view", tag, "--repo", release.repo).returncode == 99')],
     "test_a_release_that_exists"),
    ("r3_pushed_branch_left",
     [('            _git(root, "push", "origin", "--delete", branch)\n', "            pass\n")],
     "test_release_tags_pushes"),
    ("r3_branch_deleted_after_the_worktree",
     [('        _git(root, "worktree", "remove", str(worktree))\n        _git(root, "branch", "-d", branch)\n',
       '        _git(root, "branch", "-d", branch)\n'),
      ('        if release is not None and _git(root, "ls-remote", "--heads", "origin", branch):\n',
       '        _git(root, "worktree", "remove", str(worktree))\n'
       '        if release is not None and _git(root, "ls-remote", "--heads", "origin", branch):\n')],
     "refused_branch_delete"),
    ("r3_release_before_the_merge",
     [("        if release is not None:\n            _release(", "        if False:\n            _release("),
      ("        branch = _git(worktree, \"branch\", \"--show-current\")\n",
       "        branch = _git(worktree, \"branch\", \"--show-current\")\n"
       "        if release is not None:\n            _release(root, main, story, release, "
       "_summary(doc, story))\n")],
     "test_release_tags_pushes"),
    ("r4_projection_finding_ignored", [("    lines += projection.scopes(epic)[1]\n", "")],
     "test_a_projection_finding_refuses"),
    ("r4_projections_not_regenerated", [("        projection.regenerate(load(worktree))\n", "")],
     "test_the_mark_commit_carries"),
]


@pytest.mark.skipif(sys.platform == "win32", reason="the gate rows and the guard run POSIX shells")
@pytest.mark.parametrize("mutant", RELEASE_MUTANTS, ids=[m[0] for m in RELEASE_MUTANTS])
def test_release_mutant_is_killed(tmp_path: Path, mutant) -> None:
    _, edits, selection = mutant
    src = _copy(tmp_path)
    green = _child(src, selection, SUITE)
    assert green.returncode == 0, f"positive control red:\n{green.stdout[-2000:]}"
    target = src / "ahabase" / "story.py"
    text = target.read_text(encoding="utf-8")
    for span, replacement in edits:
        assert text.count(span) == 1, f"mutant span occurs {text.count(span)} times: {span!r}"
        text = text.replace(span, replacement)
    target.write_text(text, encoding="utf-8")
    red = _child(src, selection, SUITE)
    assert red.returncode == 1, f"mutant survived (rc {red.returncode}):\n{red.stdout[-2000:]}"

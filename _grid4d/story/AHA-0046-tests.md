# AHA-0046-tests

> Test definition for AHA-0046 with one test per requirement.

## Design

One row per requirement. R1 to R4 run `tests/test_story_release.py` on a scratch Epic: a local bare `origin` behind a GitHub URL (git's `insteadOf`), a recording `gh` first on PATH, ambient token variables set so their absence in `gh` is measured; each of R1 to R4 also runs the mutants of its own code (a parametrized id names the part it breaks), each killed by the row's tests. R5 checks the tree's knowledge; R6 reads the dispatched three-OS CI run of the branch and pins it to the tip.

## Definition

```yaml
pipefail: true
tests:
- name: R1_the_main_tree_commit_passes_a_story_guard
  description: "with a commit-msg hook refusing a direct main-tree commit without a chore: or wiki: first line, a second completion lands the archive commit; the story-prefixed message is refused by the hook; the window reads ASCII digits only"
  command: |
    .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_story_release.py -k "story_guard or window_reads_ascii or r1_"
  expect:
    exit_code: 0
    timeout: 300
- name: R2_a_release_epic_tags_its_release_version
  description: "the annotated v0.0002.0.0000.00 'Release DEMO-0002' on the main tip and no v<STORY>; v<STORY> without the declaration; a tag of another story and a lightweight tag refuse before any write; a name outside the Epic's series has no release version"
  command: |
    .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_story_release.py -k "release_tags or without_the_declaration or tag_of_another_story or lightweight_tag or outside_the_epics_series or r2_"
  expect:
    exit_code: 0
    timeout: 300
- name: R3_a_release_epic_pushes_and_publishes
  description: "main and the tag on origin, the gh calls' arguments and notes, no ambient token in gh, the pushed story branch removed; no origin, a non-GitHub URL (named without its userinfo), no gh, another account refuse before any write; a failed tag push leaves no local tag; a refused delete of the pushed story branch leaves the worktree and its re-run completes; a failed release and its re-run end in one release; an existing release is not created again"
  command: |
    .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_story_release.py -k "release_tags or no_origin or not_github or without_its_credential or no_gh or another_account or failed or refused_branch_delete or exists or r3_"
  expect:
    exit_code: 0
    timeout: 300
- name: R4_the_completion_leaves_every_projection_current
  description: "the stale decision history regenerated in the story's mark commit and every projection current after the completion; a projection finding refuses before any write"
  command: |
    .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_story_release.py -k "projection or mark_commit or r4_"
  expect:
    exit_code: 0
    timeout: 300
- name: R5_the_knowledge_says_what_is
  description: "validate and verify hold with current projections; the map's release row reads provided by story-lifecycle"
  command: |
    .venv/bin/ahabase validate --root . | grep -x "grid4d: holds"
    .venv/bin/ahabase verify --root . | grep -x "projections: current.*"
    grep -E "^\| [0-9]+ \| Release: the version tag, the hosted release, the push \| .* \| provided \| story-lifecycle \|" _grid4d/implementation/implementation-ahabase-development-capability-map.md
  expect:
    exit_code: 0
    timeout: 300
- name: R6_three_os_matrix_green_at_the_tip
  description: "the latest successful dispatched run on the branch passed its three OS jobs, nothing under src, tests, .github, .gitattributes or pyproject.toml changed since its commit, and the full suite is green locally in strict mode"
  command: |
    set -- $(gh run list --workflow tests --branch feature/AHA-0046-base-story-complete-passes --event workflow_dispatch --status success --limit 1 --json databaseId,headSha --jq '.[0] | "\(.databaseId) \(.headSha)"')
    test -n "$2" && test "$2" != null
    git diff --quiet "$2" HEAD -- src tests .github .gitattributes pyproject.toml
    test "$(gh run view "$1" --json jobs --jq '[.jobs[] | select(.conclusion == "success")] | length')" -eq 3
    .venv/bin/python -X warn_default_encoding -m pytest -q -p no:cacheprovider -W error::EncodingWarning tests
  expect:
    exit_code: 0
    timeout: 900
```

## Execution

| Test | Result | Date |
|------|--------|------|
| R1_the_main_tree_commit_passes_a_story_guard | ✅ | 2027-01-01 |
| R2_a_release_epic_tags_its_release_version | ✅ | 2027-01-01 |
| R3_a_release_epic_pushes_and_publishes | ✅ | 2027-01-01 |
| R4_the_completion_leaves_every_projection_current | ✅ | 2027-01-01 |
| R5_the_knowledge_says_what_is | ✅ | 2027-01-01 |
| R6_three_os_matrix_green_at_the_tip | ✅ | 2027-01-01 |

Run at 6b96d6073d0831c5c82a5bbdabb6d2fee4918d45

## Related

- [AHA-0046](AHA-0046) - the parent story

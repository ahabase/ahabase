# AHA-0048-tests

> Test definition for AHA-0048 with one test per requirement.

## Design

One row per requirement. R1 to R3 run `tests/test_artifact_map.py`: the rows and the net state on a scratch Epic's story worktree, the completion on the scratch Epic; each also runs the mutants of its own code (a parametrized id names the part it breaks), each killed by the row's tests. R4 checks the tree's knowledge; R5 reads the dispatched three-OS CI run of the branch and pins it to the tip.

## Definition

```yaml
pipefail: true
tests:
- name: R1_the_rows_are_the_story_commits_and_nothing_else
  description: "the story's commits summed per file, a non-story commit and an untracked file absent; a merge adds nothing; the story's own map is never a row; an empty story says so; the foreign-commit, merge, sum, split and own-map mutants are killed"
  command: |
    .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_artifact_map.py -k "story_commits_and_nothing_else or merge_adds_nothing or own_map_is_never or without_changes or foreign_commits_taken or merge_taken or lines_not_summed or knowledge_not_split or own_map_listed"
  expect:
    exit_code: 0
    timeout: 300
- name: R2_the_net_state_and_the_names_are_exact
  description: "created then deleted leaves no row, created again keeps its row, a deletion keeps its row, a rename is a deletion and a creation, a binary file says so, a quoted or header-shaped name lands verbatim, a name that is not UTF-8 lands escaped (Linux); the net-state, binary, NUL, header and decode mutants are killed"
  command: |
    .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_artifact_map.py -k "created_then_deleted or created_again or rename_is or binary_file or shaped_like_a_header or not_utf8 or binary_counted or every_deletion_dropped or nul_separation_dropped or path_tested_as_header or undecodable_name_crashes"
  expect:
    exit_code: 0
    timeout: 300
- name: R3_the_completion_writes_the_map_into_the_mark_commit
  description: "complete writes the map into the mark commit; a re-run over the same commits writes nothing and the map ends lines with LF; the wiring, mark-commit and rewrite mutants are killed; the completed set keeps four documents in the window and in history"
  command: |
    .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_artifact_map.py -k "into_the_mark_commit or rerun_over_the_same or complete_without_the_map or mark_commit_taken or rerun_rewrites"
    .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_story.py -k "keeps_the_set_in_window or archives_never_deletes"
  expect:
    exit_code: 0
    timeout: 300
- name: R4_the_knowledge_says_what_is
  description: "validate and verify hold with current projections; the map's row 24 reads provided by artifact-map"
  command: |
    .venv/bin/ahabase validate --root . | grep -x "grid4d: holds"
    .venv/bin/ahabase verify --root . | grep -x "projections: current.*"
    grep -E "^\| 24 \| The artifact map of a completed story \| every story \| provided \| artifact-map \|" _grid4d/implementation/implementation-ahabase-development-capability-map.md
  expect:
    exit_code: 0
    timeout: 300
- name: R5_three_os_matrix_green_at_the_tip
  description: "the latest successful dispatched run on the branch passed its three OS jobs, nothing under src, tests, .github, .gitattributes or pyproject.toml changed since its commit, and the full suite is green locally in strict mode"
  command: |
    set -- $(gh run list --workflow tests --branch feature/AHA-0048-base-writes-the-artifact-map --event workflow_dispatch --status success --limit 1 --json databaseId,headSha --jq '.[0] | "\(.databaseId) \(.headSha)"')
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
| R1_the_rows_are_the_story_commits_and_nothing_else | ✅ | 2027-01-02 |
| R2_the_net_state_and_the_names_are_exact | ✅ | 2027-01-02 |
| R3_the_completion_writes_the_map_into_the_mark_commit | ✅ | 2027-01-02 |
| R4_the_knowledge_says_what_is | ✅ | 2027-01-02 |
| R5_three_os_matrix_green_at_the_tip | ✅ | 2027-01-02 |

Run at c97a37fd2ba8569e7ea039de0583bfd8ddffcf94

## Related

- [AHA-0048](AHA-0048) - Parent story

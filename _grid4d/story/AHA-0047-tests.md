# AHA-0047-tests

> Test definition for AHA-0047 with one test per requirement.

## Design

One row per requirement. R1 to R4 run `tests/test_knowledge_map.py`: the writer on a map file, the hook on a scratch Epic's story worktree (a second repository beside it), the door through the CLI, the completion on the scratch Epic; each also runs the mutants of its own code (a parametrized id names the part it breaks), each killed by the row's tests. R5 checks the tree's knowledge; R6 reads the dispatched three-OS CI run of the branch and pins it to the tip.

## Definition

```yaml
pipefail: true
tests:
- name: R1_one_row_function_writes_the_map
  description: "a row lands in its section and the placeholder leaves; a stronger action moves the row, a weaker one is a duplicate; a missing section is created and a foreign action refused; the kind follows the name; the rank and placeholder mutants are killed"
  command: |
    .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_knowledge_map.py -k "row_lands or stronger_action or missing_section or row_kind or rank_ignored or placeholder_kept"
  expect:
    exit_code: 0
    timeout: 300
- name: R2_the_agent_hook_records_the_sessions_reads_and_writes
  description: "Read, Write and Edit in the story tree recorded; a main-tree read of a document the story holds recorded; a generated page recorded as Generated; a completed story and a tree on no story branch record nothing; the door exits 0 on any input and any event shape; a held map lock refuses the hook by name and frees after the release; the frozen-map, door, shape and lock mutants are killed"
  command: |
    .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_knowledge_map.py -k "reads_writes_and_edits or main_tree_read or generated_page or completed_story or always_exits_zero or completed_not_frozen or door_exits_red or event_shape_unchecked or refuses_the_hook or lock_removed"
  expect:
    exit_code: 0
    timeout: 300
- name: R3_only_the_storys_own_repository_enters
  description: "a shell command records its documents but not a revision; another repository's document, the story's record and what the tree lacks are skipped; a drive letter and either separator spell one path; the containment and spelling mutants are killed"
  command: |
    .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_knowledge_map.py -k "shell_command or another_repositorys or what_the_tree_lacks or foreign_repository_recorded or absent_in_tree_recorded or story_record_recorded or revision_spelling_recorded or windows_spelling or windows_drive_dropped or backslash_separator_dropped"
  expect:
    exit_code: 0
    timeout: 300
- name: R4_the_completion_adds_the_rows_git_shows
  description: "complete writes the Created and Updated rows in the mark commit, not for a removed document nor a non-story commit; the net state folds adds, deletes and renames; the id ends at a word boundary; a held map lock refuses complete with the tree unchanged and the re-run completes; the reconcile and lock-order mutants are killed"
  command: |
    .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_knowledge_map.py -k "rows_git_shows or net_state or word_boundary or complete_without_the_rows or removed_document_gets_a_row or foreign_commits_taken or rename_out_of_archive or refuses_complete_before_any_write or mark_before_the_lock"
  expect:
    exit_code: 0
    timeout: 300
- name: R5_the_knowledge_says_what_is
  description: "validate and verify hold with current projections; the map's row 5 reads provided by knowledge-map-logging"
  command: |
    .venv/bin/ahabase validate --root . | grep -x "grid4d: holds"
    .venv/bin/ahabase verify --root . | grep -x "projections: current.*"
    grep -E "^\| 5 \| Record the knowledge a story consumes into its knowledge map \| .* \| provided \| knowledge-map-logging \|" _grid4d/implementation/implementation-ahabase-development-capability-map.md
  expect:
    exit_code: 0
    timeout: 300
- name: R6_three_os_matrix_green_at_the_tip
  description: "the latest successful dispatched run on the branch passed its three OS jobs, nothing under src, tests, .github, .gitattributes or pyproject.toml changed since its commit, and the full suite is green locally in strict mode"
  command: |
    set -- $(gh run list --workflow tests --branch feature/AHA-0047-base-records-the-knowledge-a --event workflow_dispatch --status success --limit 1 --json databaseId,headSha --jq '.[0] | "\(.databaseId) \(.headSha)"')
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
| R1_one_row_function_writes_the_map | ✅ | 2027-01-02 |
| R2_the_agent_hook_records_the_sessions_reads_and_writes | ✅ | 2027-01-02 |
| R3_only_the_storys_own_repository_enters | ✅ | 2027-01-02 |
| R4_the_completion_adds_the_rows_git_shows | ✅ | 2027-01-02 |
| R5_the_knowledge_says_what_is | ✅ | 2027-01-02 |
| R6_three_os_matrix_green_at_the_tip | ✅ | 2027-01-02 |

Run at 1f345cbb9bfc91658c394954681a3260d412a436

## Related

- [AHA-0047](AHA-0047) - Parent story


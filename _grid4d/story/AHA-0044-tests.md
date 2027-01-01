# AHA-0044-tests

> Test definition for AHA-0044 with one test per requirement.

## Design

One row per requirement. R1 to R5 run from a clean export with nothing but the base installed; each red control named in a requirement lives inside the suite its row calls. The R4 live leg needs the proven digest, which a clean export does not carry: it runs on the development machine (a harness kept off the public tree), and its measurement is recorded in the story's Notes. Both parity levels compare the readings, not the loader (both sides read through `load_journal`), and the cold reference renders its lines without a repository, so the loader and the delta by class (`delta_classes`, `sha_known`) are pinned by `test_review.py` and its mutants, the delta also by the live leg. R6 reads the dispatched three-OS CI run of the branch and pins it to the tip.

## Definition

```yaml
pipefail: true
tests:
- name: R1_the_board_reads_a_round
  description: "every branch of the board on fixture rows: the commit a row names, the story tip, the answer rule, the older-request target, the seat set, the wait, the delta and the lines"
  command: |
    .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_review.py -k "not door"
  expect:
    exit_code: 0
    timeout: 300
- name: R2_the_door_reads_a_named_journal
  description: "board prints the state and the seat lines; wait exits 0 only when every seat answered; no journal named is exit 2; --epic reads its data directory"
  command: |
    .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_review.py -k door
    rc=0; .venv/bin/ahabase review board --story S-1 >/dev/null 2>&1 || rc=$?; test "$rc" -eq 2
  expect:
    exit_code: 0
    timeout: 300
- name: R3_every_guarantee_has_a_red_control
  description: "each mutant applied to a copy of the source is killed with exit 1 after a green positive control, and an equivalent mutant survives"
  command: |
    .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_review_mutants.py
  expect:
    exit_code: 0
    timeout: 600
- name: R4_the_same_readings_as_the_proven_digest
  description: "the cold parity against the recorded reference reports 0 differing boards over its population, and a planted difference in each dimension is reported"
  command: |
    .venv/bin/python -m pytest -q -s -p no:cacheprovider tests/test_review_parity.py -k cold_parity | grep -E "cold parity: [0-9]+ stories, [0-9]+ rows, [0-9]+ boards, 0 differing"
    .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_review_parity.py -k planted
  expect:
    exit_code: 0
    timeout: 300
- name: R5_the_knowledge_says_what_is
  description: "validate and verify hold with current projections; the map's rows 11 and 13 name review-board"
  command: |
    .venv/bin/ahabase validate --root . | grep -x "grid4d: holds"
    .venv/bin/ahabase verify --root . | grep -x "projections: current.*"
    grep -F "| 11 | Review requests and verdicts bound to a tip | every review | partial - not provided: sending them | review-board | 5 |" _grid4d/implementation/implementation-ahabase-development-capability-map.md
    grep -F "| 13 | Review seats derived from the chat log | every review | partial - not provided: the per-request seat records | review-board | 5 |" _grid4d/implementation/implementation-ahabase-development-capability-map.md
  expect:
    exit_code: 0
    timeout: 300
- name: R6_three_os_matrix_green_at_the_tip
  description: "the latest successful dispatched run on the branch passed its three OS jobs, nothing under src, tests, .github, .gitattributes or pyproject.toml changed since its commit, and the full suite is green locally in strict mode"
  command: |
    set -- $(gh run list --workflow tests --branch feature/AHA-0044-review-seats-and-verdicts --event workflow_dispatch --status success --limit 1 --json databaseId,headSha --jq '.[0] | "\(.databaseId) \(.headSha)"')
    test -n "$2"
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
| R1_the_board_reads_a_round | ✅ | 2027-01-01 |
| R2_the_door_reads_a_named_journal | ✅ | 2027-01-01 |
| R3_every_guarantee_has_a_red_control | ✅ | 2027-01-01 |
| R4_the_same_readings_as_the_proven_digest | ✅ | 2027-01-01 |
| R5_the_knowledge_says_what_is | ✅ | 2027-01-01 |
| R6_three_os_matrix_green_at_the_tip | ✅ | 2027-01-01 |

Run at 0a82ecd3dd75e567d489e48f0ac8c318f313a4e0

## Related

- [AHA-0044](AHA-0044) - Parent story

---
## _behavior

enforced_by:
  - pattern: gof-behavioral-template-method
    how: tests skeleton minted per story (R-per-requirement rows)
  - pattern: gof-behavioral-interpreter
    how: _behavior validation plus the stop-hook coverage matcher reading Execution rows

validation:
  required_sections: [Design, Definition, Execution]
  definition_format: yaml_code_block

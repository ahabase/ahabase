# AHA-0045-tests

> Test definition for AHA-0045 with one test per requirement.

## Design

One row per requirement. R1 to R4 run from a clean export with nothing but the base installed, on fixture stories inside `tests/test_decision_history.py`; each of R1 to R3 also runs the mutants of its own code (a parametrized id names the part it breaks), each killed by the row's tests. R5 reads the dispatched three-OS CI run of the branch and pins it to the tip.

## Definition

```yaml
pipefail: true
tests:
- name: R1_the_history_reads_every_entry
  description: "every record field on fixture stories: an archived story read, a successor from another story, an open entry without a chosen option, a story without a Decisions block contributing nothing"
  command: |
    .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_decision_history.py -k "test_history_ or successor"
  expect:
    exit_code: 0
    timeout: 300
- name: R2_the_history_is_a_projection
  description: "grouped by capability under the index headings, an entry under each capability it concerns; idempotent over its own output and stale after an entry is added, found by projection --check and verify; each classification finding; this Epic's history current with every entry classified"
  command: |
    .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_decision_history.py -k projection
  expect:
    exit_code: 0
    timeout: 300
- name: R3_a_new_ask_names_its_precedent
  description: "an open story's entry without a precedent or concerns, with a precedent that is no earlier entry or still open, or with an undefined capability is reported by check_links and by validate; a completed story is not re-judged; the story pattern names both fields"
  command: |
    .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_decision_history.py -k "precedent or concerns"
  expect:
    exit_code: 0
    timeout: 300
- name: R4_the_knowledge_says_what_is
  description: "validate and verify hold with current projections; the map's decision-history row reads provided"
  command: |
    .venv/bin/ahabase validate --root . | grep -x "grid4d: holds"
    .venv/bin/ahabase verify --root . | grep -x "projections: current.*"
    grep -E "^\| [0-9]+ \| The decision history: every answered ask and the precedent of a new one \| .* \| provided \| decision-history \|" _grid4d/implementation/implementation-ahabase-development-capability-map.md
  expect:
    exit_code: 0
    timeout: 300
- name: R5_three_os_matrix_green_at_the_tip
  description: "the latest successful dispatched run on the branch passed its three OS jobs, nothing under src, tests, .github, .gitattributes or pyproject.toml changed since its commit, and the full suite is green locally in strict mode"
  command: |
    set -- $(gh run list --workflow tests --branch feature/AHA-0045-decision-history-projection-and-precedent-check --event workflow_dispatch --status success --limit 1 --json databaseId,headSha --jq '.[0] | "\(.databaseId) \(.headSha)"')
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
| R1_the_history_reads_every_entry | ✅ | 2027-01-01 |
| R2_the_history_is_a_projection | ✅ | 2027-01-01 |
| R3_a_new_ask_names_its_precedent | ✅ | 2027-01-01 |
| R4_the_knowledge_says_what_is | ✅ | 2027-01-01 |
| R5_three_os_matrix_green_at_the_tip | ✅ | 2027-01-01 |

Run at 41cfb1671d3d36e7c558a15e196e7a8f5848739a

## Related

- [AHA-0045](AHA-0045) - the parent story

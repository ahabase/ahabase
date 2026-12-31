# AHA-0043-tests

> Test definition for AHA-0043 with one test per requirement.

## Design

One row per requirement. R1 to R3 run locally, each with the red control named in its requirement inside the suite it calls. R4 reads the dispatched three-OS CI run of the branch and pins it to the tip. The run passes only if no code, test or CI file changed after the run's commit.

## Definition

```yaml
pipefail: true
tests:
- name: R1_every_text_channel_names_utf8
  description: "the census finds no implicit file or pipe call in the package and finds a planted call of each form; through both entries a cp1252-stdio child prints the runner's mark and reads a UTF-8 stdin without a traceback; the CI suite step carries the strict-encoding flags"
  command: |
    .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_encoding.py
    grep -F -- "python -X warn_default_encoding -m pytest -q -W error::EncodingWarning" .github/workflows/tests.yml
  expect:
    exit_code: 0
    timeout: 300
- name: R2_checkout_independent_bytes_and_paths
  description: "every tracked file is LF in the index, the eol attribute resolves to lf, and the parity suite passes against its unchanged recorded fixture, and the engine writes a Windows anchor with forward slashes"
  command: |
    test -z "$(git ls-files --eol | awk '$1 != "i/lf" && $1 != "i/none"')"
    git check-attr eol -- _grid4d/story/history/AHA-0001-tests.md | grep -x "_grid4d/story/history/AHA-0001-tests.md: eol: lf"
    .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_story_tests_parity.py tests/test_story_tests_paths.py
  expect:
    exit_code: 0
    timeout: 300
- name: R3_live_tree_verdict_equals_ci
  description: "a copy of the tip with a _generated/ page carrying a broken link passes verify and validate; the stated-coverage test pins the skip per path component"
  command: |
    .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_grid4d.py -k special_folder_coverage
    d=$(mktemp -d)
    git archive HEAD | tar -x -C "$d"
    mkdir -p "$d/_grid4d/_generated"
    printf '# page\n\nSee [Nope](ontology-nope-blueprint).\n' > "$d/_grid4d/_generated/page.md"
    .venv/bin/ahabase verify --root "$d" | grep -x "links: holds.*"
    .venv/bin/ahabase validate --root "$d" | grep -x "grid4d: holds"
    rm -rf "${d:?}"
  expect:
    exit_code: 0
    timeout: 300
- name: R4_three_os_matrix_green_at_the_tip
  description: "the latest successful dispatched run on the branch passed its three OS jobs, nothing under src, tests, .github, .gitattributes or pyproject.toml changed since its commit, and the full suite is green locally in strict mode"
  command: |
    set -- $(gh run list --workflow tests --branch feature/AHA-0043-full-suite-green-on-windows --event workflow_dispatch --status success --limit 1 --json databaseId,headSha --jq '.[0] | "\(.databaseId) \(.headSha)"')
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
| R1_every_text_channel_names_utf8 | ✅ | 2026-12-31 |
| R2_checkout_independent_bytes_and_paths | ✅ | 2026-12-31 |
| R3_live_tree_verdict_equals_ci | ✅ | 2026-12-31 |
| R4_three_os_matrix_green_at_the_tip | ✅ | 2026-12-31 |

Run at 404df7c06ae739786f8ea9e208b992cf998c07e7

## Related

- [AHA-0043](AHA-0043) - Parent story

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

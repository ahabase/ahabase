# AHA-0041-tests

> Test definition for AHA-0041 with one test per requirement.

## Design

One row per requirement, each runnable from a cold export with nothing but the base installed (R2 runs the others there through the door). The rows use the tree's own `.venv` (an editable install of the tree). The R3 live leg needs the proven runner, which a cold export does not carry: it runs on the development machine (`playground/parity.py`), its run pinned to the head and recorded in the story's Notes; the cold leg (the recorded reference) is a row here.

## Definition

```yaml
pipefail: true
tests:
- name: R1_engine_surface_and_mutants
  description: the frozen surface and every behavior (rows "not run" measured by marker files), and a mutant per guarantee killed on a copy of the source, with the harness's own surviving-mutant control
  command: .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_story_tests.py tests/test_story_tests_mutants.py
  expect:
    exit_code: 0
    timeout: 600
- name: R2_door_green_from_a_cold_export
  description: an export of the head with a fresh venv holding only the base runs this file's other rows green through the ahabase door
  command: 'd=$(mktemp -d) && git archive HEAD | tar -x -C "$d" && cd "$d" && git init -q && git add -A && git -c user.name=cold -c user.email=cold@example.invalid commit -qm export && uv venv -q --python 3.13 .venv && uv pip install -q --python .venv/bin/python -e ".[test]" && env -u PYTHONPATH .venv/bin/ahabase story test _grid4d/story/AHA-0041-tests.md --only R1_engine_surface_and_mutants,R3_parity_with_the_recorded_reference && cd / && rm -rf "$d" && echo R2_OK'
  expect:
    exit_code: 0
    stdout_contains: R2_OK
    timeout: 900
- name: R3_parity_with_the_recorded_reference
  description: the base's static records of every recorded story tests file equal the proven runner's recording (zero differences, the population counted), the hermetic fixture rows give the recorded outcomes in both frames, every dimension's planted difference is reported, and a drifted base source turns the comparison red
  command: '.venv/bin/python -m pytest -q -s -p no:cacheprovider tests/test_story_tests_parity.py | grep -E "cold parity: [0-9]+ files, [0-9]+ rows, 0 differing" && .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_story_tests_mutants.py -k parity'
  expect:
    exit_code: 0
    timeout: 300
```

## Execution

| Test | Result | Date |
|------|--------|------|

## Related

- [AHA-0041](AHA-0041) - Parent story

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

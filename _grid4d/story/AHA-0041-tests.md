# AHA-0041-tests

> Test definition for AHA-0041 with one test per requirement.

## Design

One row per requirement, each runnable from a cold export with nothing but the base installed (R2 runs the others there through the door). The rows use the tree's own `.venv` (an editable install of the tree). The R3 live leg needs the proven runner, which a cold export does not carry: it runs on the development machine (a harness kept off the public tree, D-4), its run pinned to the head and recorded in the story's Notes; the cold leg (the recorded reference) is a row here.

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
  description: an export of the head (no history) with a fresh venv holding the base and its test extra runs every row the export can run - R1, R3, R4 and R6 - green through the ahabase door (R2 is this run, R5's history leg needs the history; D-3)
  command: 'd=$(mktemp -d) && git archive HEAD | tar -x -C "$d" && cd "$d" && git init -q && git add -A && git -c user.name=cold -c user.email=cold@example.invalid commit -qm export && uv venv -q --python 3.13 .venv && uv pip install -q --python .venv/bin/python -e ".[test]" && env -u PYTHONPATH .venv/bin/ahabase story test _grid4d/story/AHA-0041-tests.md --only R1_engine_surface_and_mutants,R3_parity_with_the_recorded_reference,R4_the_completion_gate_runs_the_rows,R6_knowledge_kept_true && cd / && rm -rf "$d" && echo R2_OK'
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
- name: R4_the_completion_gate_runs_the_rows
  description: a red row, the unfilled template row, a definition that cannot run, rows that dirty the worktree and rows that move its head each refuse with none of the six writes made (mark, tag, merge commit, archive commit, worktree removal, branch deletion) and the tests file restored; the green fixture completes; the gate mutants (skipped, after the merge, red ignored, file not restored, dirt ignored, head move ignored) are killed; the lifecycle suites and the consumer leg complete through the gate
  command: '.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_story_gate.py -k r4 && .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_story.py tests/test_story_parallel.py && AHABASE_LEG_PYTHON=python3.13 ./tests/consumer-leg.sh | grep -c "R1_filled: PASS" | grep -qx 2'
  expect:
    exit_code: 0
    timeout: 900
- name: R5_the_archive_rehearsal
  description: an archive that leaves an unresolved link and an open ask that the marking turns into a finding each refuse with nothing written; so do a finding the tip already carries and a link the story's own commit breaks, while the clean tree completes; the rehearsal and the completion share one marking and one window; the rehearsal mutants (skipped, window skipped, window no-op, marking skipped, delta not absolute, delta missing the story's own break, real marking diverging) are killed; and the AHA-0040 R2 simulation still passes, its tests file located in story/ or story/history/ and restored after the run
  command: '.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_story_gate.py -k r5 && f= && for c in _grid4d/story/AHA-0040-tests.md _grid4d/story/history/AHA-0040-tests.md; do if [ -f "$c" ]; then f=$c; fi; done && test -n "$f" && k=$(mktemp) && cp "$f" "$k" && rc=0 && { env -u PYTHONPATH .venv/bin/ahabase story test "$f" --only R2_the_next_archive_is_validated || rc=$?; } && cp "$k" "$f" && rm "$k" && git diff --quiet -- "$f" && test "$rc" = 0'
  expect:
    exit_code: 0
    timeout: 600
- name: R6_knowledge_kept_true
  description: the capability map names rows 6, 15 and 16 provided with the index's vocabulary and its summary counts them; validate and verify hold on a cold export of the head
  command: '.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_capability_map.py && grep -qx "| 6 | .* | provided | story-test-runner | 8 |" _grid4d/implementation/implementation-ahabase-development-capability-map.md && d=$(mktemp -d) && git archive HEAD | tar -x -C "$d" && env -u PYTHONPATH .venv/bin/ahabase validate --root "$d" && env -u PYTHONPATH .venv/bin/ahabase verify --root "$d" && rm -rf "$d" && echo R6_OK'
  expect:
    exit_code: 0
    stdout_contains: R6_OK
    timeout: 300
```

## Execution

| Test | Result | Date |
|------|--------|------|
| R3_parity_with_the_recorded_reference | ✅ | 2026-12-30 |
| R6_knowledge_kept_true | ✅ | 2026-12-30 |
| R5_the_archive_rehearsal | ✅ | 2026-12-30 |
| R1_engine_surface_and_mutants | ✅ | 2026-12-30 |
| R4_the_completion_gate_runs_the_rows | ✅ | 2026-12-30 |
| R2_door_green_from_a_cold_export | ✅ | 2026-12-30 |

Run at 83b5242b8aa048d7b5a9fa2eb233896051b23365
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

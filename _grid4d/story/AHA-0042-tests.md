# AHA-0042-tests

> Test definition for AHA-0042 with one test per requirement.

## Design

One row per requirement. R3's row covers the verify gate; per D-1 the projection is run by hand before completing, and the stale gate holds every path.

## Definition

```yaml
pipefail: true
tests:
- name: R1_derived_coverage_and_mutants
  description: coverage, the base-capability cell and the summary are derived from the declared parts; the same bytes on every run; every row R4 does not correct keeps its AHA-0040 word and cell; a part losing its capability, an undefined capability and an undeclared one each flip the row; a mutant per guarantee is killed on a copy of the source
  command: .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_capability_map.py -k "derived or flips or covers_nothing or keeps_every_row or refused or mutant_is_killed or stops_declaring"
  expect:
    exit_code: 0
    timeout: 300
- name: R2_completeness
  description: an index capability no row names and no outside entry declares is a finding, so is an outside entry without a reason or also named by a row; the real map accounts for all 27 index capabilities with no finding
  command: '.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_capability_map.py -k "completeness or current_and_complete" && .venv/bin/ahabase verify --root . | grep -x "capabilities: holds (27 defined)"'
  expect:
    exit_code: 0
    timeout: 300
- name: R3_verify_refuses_a_stale_projection
  description: a hand edit of the generated table turns verify and projection --check red; projection writes it back and verify reports the projections current
  command: .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_capability_map.py -k verify_reports_a_stale_map
  expect:
    exit_code: 0
    timeout: 300
- name: R4_projections_current_at_the_tip
  description: every base projection is current at the tip (the ontology maps and the capability map), verify holds, and the full suite is green
  command: '.venv/bin/ahabase projection --root . --check && .venv/bin/ahabase verify --root . && .venv/bin/python -m pytest -q -p no:cacheprovider tests'
  expect:
    exit_code: 0
    timeout: 900
```

## Execution

| Test | Result | Date |
|------|--------|------|
| R1_derived_coverage_and_mutants | ✅ | 2026-12-31 |
| R2_completeness | ✅ | 2026-12-31 |
| R3_verify_refuses_a_stale_projection | ✅ | 2026-12-31 |
| R4_projections_current_at_the_tip | ✅ | 2026-12-31 |

Run at 2be92949dbcc7110a779ae3a6e1248a85e77900a

## Related

- [AHA-0042](AHA-0042) - Parent story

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

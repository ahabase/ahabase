# AHA-0038-tests

> Test definition for AHA-0038 with one test per requirement.

## Design

Test requirements for AHA-0038. One test per requirement: the three blueprints exist with their placement and validate clean (R1-R3); the package story pattern carries the Decisions block as an H3 (R4); each shape violation of a decision entry is reported and the check folds into validate (R5, `tests/test_decision.py`, with the full suite green); the ontology index lists the three concepts (R6). The rows run from the story worktree's own source (`PYTHONPATH=$PWD/src`), never the installed binary, which runs the main clone's code.

## Definition

```yaml
pipefail: true
tests:
  - name: R1_story_blueprint_in_the_base
    description: 'the Story blueprint exists, is placed base in layer 1, names no evolucean document, and the tree validates and verifies clean from the worktree source'
    command: 'f=_grid4d/ontology/ontology-story-blueprint.md; test -f $f && grep -q "^\*\*Placement:\*\* base - layer 1" $f && ! grep -qi evolucean $f && PYTHONPATH=$PWD/src ~/ahabase/ahabase/.venv/bin/python -m ahabase validate && PYTHONPATH=$PWD/src ~/ahabase/ahabase/.venv/bin/python -m ahabase verify'
    expect:
      exit_code: 0
  - name: R2_decision_blueprint_parts_and_rule
    description: 'the Decision blueprint names the four parts, the three consequence kinds, the meaningfulness rule and the base/method split'
    command: 'f=_grid4d/ontology/ontology-decision-blueprint.md; for w in "**Situation**" "**Question**" "**Options**" "**Answer**" "**enables**" "**excludes**" "**obliges**" "Meaningful or not asked" "Base and method"; do grep -qF "$w" $f || exit 1; done'
    expect:
      exit_code: 0
  - name: R3_competence_boundary_three_sides
    description: 'the Competence Boundary blueprint names the Human, Software and LLM sides and links the Decision blueprint'
    command: 'f=_grid4d/ontology/ontology-competence-boundary-blueprint.md; grep -qF "**Human**" $f && grep -qF "**Software**" $f && grep -qF "**LLM**" $f && grep -qF "(ontology-decision-blueprint)" $f'
    expect:
      exit_code: 0
  - name: R4_story_pattern_carries_the_decisions_block
    description: 'the package story template holds the Decisions H3 with the meaningfulness rule, and no new required section'
    command: 'PYTHONPATH=$PWD/src ~/ahabase/ahabase/.venv/bin/python -m pytest -q tests/test_decision.py::test_the_package_story_pattern_carries_the_block'
    expect:
      exit_code: 0
  - name: R5_decision_shape_checked_and_suite_green
    description: 'every shape violation of a decision entry is reported, the check folds into validate, and the full suite stays green'
    command: 'PYTHONPATH=$PWD/src ~/ahabase/ahabase/.venv/bin/python -m pytest -q'
    expect:
      exit_code: 0
  - name: R6_index_lists_the_three_concepts
    description: 'the ontology index links the Story, Decision and Competence Boundary blueprints'
    command: 'f=_grid4d/ontology/00-ahabase-ontology-index.md; grep -qF "(ontology-story-blueprint)" $f && grep -qF "(ontology-decision-blueprint)" $f && grep -qF "(ontology-competence-boundary-blueprint)" $f'
    expect:
      exit_code: 0
```

## Execution

| Test | Result | Date |
|------|--------|------|
| R1_story_blueprint_in_the_base | ✅ | 2026-12-29 |
| R2_decision_blueprint_parts_and_rule | ✅ | 2026-12-29 |
| R3_competence_boundary_three_sides | ✅ | 2026-12-29 |
| R4_story_pattern_carries_the_decisions_block | ✅ | 2026-12-29 |
| R5_decision_shape_checked_and_suite_green | ✅ | 2026-12-29 |
| R6_index_lists_the_three_concepts | ✅ | 2026-12-29 |

Run at 2ff4b648bdf561a910005a86655941af40c3d03b

## Related

- [AHA-0038](AHA-0038) - Parent story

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

# AHA-0039-tests

> Test definition for AHA-0039: one test per requirement.

## Design

Test requirements for AHA-0039. One test per requirement: the normative surface names no method and the structural import guard catches an undeclared import (R1); a clean export of the story head validates and verifies with no generator exception, and a name outside the repository is reported (R2); the CI workflow runs validate and verify after the suite (R3); each picture form, the missing picture and the completed-story exemption, with the full suite green (R4). The rows run from the story worktree's own source (`PYTHONPATH=$PWD/src`), never the installed binary, which runs the main clone's code. The R1 row names the method in its search pattern: a story document is a record (D-1, option C).

## Definition

```yaml
pipefail: true
tests:
  - name: R1_normative_surface_names_no_method
    description: 'no file of the ontology, implementation, subepic, src or tests names the method or its CLI, and the structural import guard reports an undeclared import (control)'
    command: '! git grep -n -i -E "evolucean|knowledge.usage" -- _grid4d/ontology _grid4d/implementation _grid4d/subepic src tests && PYTHONPATH=$PWD/src ~/ahabase/ahabase/.venv/bin/python -m pytest -q tests/test_plugins.py::test_package_never_imports_the_core tests/test_plugins.py::test_the_import_guard_catches_an_undeclared_import tests/llm/test_no_method_import.py'
    expect:
      exit_code: 0
  - name: R2_no_link_leaves_the_repository
    description: 'a clean export of the story head validates and verifies with no generator exception declared, and a header naming a blueprint outside the repository is reported (control)'
    command: 'd=$(mktemp -d) && git archive HEAD | tar -x -C $d && (cd $d && git init -q && PYTHONPATH=$d/src ~/ahabase/ahabase/.venv/bin/python -m ahabase validate && PYTHONPATH=$d/src ~/ahabase/ahabase/.venv/bin/python -m ahabase verify | grep -F "links: holds" | grep -F " 0 declared hook rows exempted") && ! grep -rn "GENERATOR_EXCEPTIONS" src && PYTHONPATH=$PWD/src ~/ahabase/ahabase/.venv/bin/python -m pytest -q tests/test_vocabulary.py::test_no_name_is_exempt'
    expect:
      exit_code: 0
  - name: R3_ci_runs_validate_and_verify
    description: 'the workflow runs ahabase validate and ahabase verify, both after the suite step'
    command: 'f=.github/workflows/tests.yml; s=$(grep -n "run: python -m pytest -q" $f | cut -d: -f1); v=$(grep -n "run: python -m ahabase validate" $f | cut -d: -f1); w=$(grep -n "run: python -m ahabase verify" $f | cut -d: -f1); test -n "$s" && test -n "$v" && test -n "$w" && test $v -gt $s && test $w -gt $s'
    expect:
      exit_code: 0
  - name: R4_an_ask_carries_a_picture_and_suite_green
    description: 'each picture form holds, a missing or outside picture is reported, a completed story is exempt, and the full suite stays green'
    command: 'PYTHONPATH=$PWD/src ~/ahabase/ahabase/.venv/bin/python -m pytest -q tests/test_decision.py -k "picture" && PYTHONPATH=$PWD/src ~/ahabase/ahabase/.venv/bin/python -m pytest -q'
    expect:
      exit_code: 0
```

## Execution

| Test | Result | Date |
|------|--------|------|
| R1_normative_surface_names_no_method | ✅ | 2026-12-30 |
| R2_no_link_leaves_the_repository | ✅ | 2026-12-30 |
| R3_ci_runs_validate_and_verify | ✅ | 2026-12-30 |
| R4_an_ask_carries_a_picture_and_suite_green | ✅ | 2026-12-30 |

Row polarity rehearsed at 0e52c4b (R1 red on an added mention, R3 red on a dropped verify step).

Run at c6515c34476126975fe57a7053067c7a9f5a0aba

## Related

- [AHA-0039](AHA-0039) - the parent story

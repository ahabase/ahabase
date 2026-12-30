# AHA-0040-tests

> Test definition for AHA-0040: one test per requirement.

## Design

Test requirements for AHA-0040. One test per requirement.

## Definition

```yaml
pipefail: true
tests:
- name: R1_paths_survive_the_archive
  description: an archived story path resolves as a link and as a Changed path; a story path that exists nowhere and a non-story path found only in another history/ are reported
  command: PYTHONPATH=$PWD/src ~/ahabase/ahabase/.venv/bin/python -m pytest -q tests/test_vocabulary.py::test_a_path_link_into_the_story_folder_survives_the_archive tests/test_decision.py::test_a_changed_story_path_resolves_after_its_archival
  expect:
    exit_code: 0
- name: R2_the_next_archive_is_validated
  description: an export of the head, its in-progress story marked completed and the archive window applied by the engine itself (history/ must grow), validates and verifies; the same simulation on the AHA-0039 merge (before R1) reports both findings main showed, by name (control)
  command: 'sim() { d=$(mktemp -d) && git archive $1 | tar -x -C $d && (cd $d && git init -q && for f in _grid4d/story/AHA-[0-9][0-9][0-9][0-9].md; do sed -i.bak "s/^\*\*Status:\*\* in_progress$/**Status:** completed/" $f && rm $f.bak; done && b=$(ls _grid4d/story/history | wc -l) && PYTHONPATH=$d/src ~/ahabase/ahabase/.venv/bin/python -c "from pathlib import Path; from ahabase.epic import load; from ahabase.story import _archive_window; _archive_window(load(Path.cwd()))" && test "$(ls _grid4d/story/history | wc -l)" -gt "$b" && PYTHONPATH=$d/src ~/ahabase/ahabase/.venv/bin/python -m ahabase validate && PYTHONPATH=$d/src ~/ahabase/ahabase/.venv/bin/python -m ahabase verify); }; sim HEAD && ! sim 73a3662 >/dev/null 2>&1 && o=$(sim 73a3662 2>&1 || true) && echo "$o" | grep -F "unresolved-link: _grid4d/idea/idea-single-push-story-completion.md - does not resolve: ../story/AHA-0037" >/dev/null && echo "$o" | grep -F "decision: _grid4d/story/AHA-0039.md - D-1: changed path does not exist: _grid4d/story/AHA-0037.md" >/dev/null'
  expect:
    exit_code: 0
- name: R3_the_capability_map_and_suite_green
  description: every map row names an index capability exactly when covered, the summary counts the rows, the map names no method, and the full suite stays green
  command: '! grep -n -i -E "evolucean|knowledge.usage" _grid4d/implementation/implementation-ahabase-development-capability-map.md && PYTHONPATH=$PWD/src ~/ahabase/ahabase/.venv/bin/python -m pytest -q tests/test_capability_map.py && PYTHONPATH=$PWD/src ~/ahabase/ahabase/.venv/bin/python -m pytest -q'
  expect:
    exit_code: 0
```

## Execution

| Test | Result | Date |
|------|--------|------|
| R1_paths_survive_the_archive | ✅ | 2026-12-30 |
| R2_the_next_archive_is_validated | ❌ | 2026-12-30 |
| R3_the_capability_map_and_suite_green | ✅ | 2026-12-30 |

Run at f3d711d3686b13ad8df2b7b7bd150e29da6fa9d0

## Related

- [AHA-0040](AHA-0040) - the parent story

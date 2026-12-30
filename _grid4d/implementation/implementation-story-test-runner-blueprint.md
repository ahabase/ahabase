# ahabase Story Test Runner Blueprint

> A story's tests file run by the base: the yaml rows of `## Definition` executed in their frame from the tree root, each judged by its `expect` block, the `## Execution` table flipped and the head the run saw stamped - the engine a consumer imports and the door `ahabase story test`.

**Implements:** [ontology-story-blueprint](ontology-story-blueprint) - within [implementation-ahabase-architecture-blueprint](implementation-ahabase-architecture-blueprint)
**Story:** [AHA-0041](AHA-0041)
**Code:** story_tests.__init__, story_tests.spec, story_tests.definition, story_tests.command, story_tests.context, story_tests.expectations, story_tests.table, story_tests.engine

## Overview

A migration of a proven runner, not a new invention: the surface and the signature of `run_tests_from_file` are a frozen seam contract, so a consumer that ran the proven runner reaches this one by import. The engine owns the format and the run - the parse, the definition errors and the pipeline lint, the two frames, the timeout, the cwd anchor, the judges, the table and the stamp. The caller owns its values and its method: the values of its own `{name}` variables, any refusal of its own, and its own expect keys, each passed in, never written into the base.

## Rules

1. **The surface is frozen** - `TestSpec`, `TestResult`, `parse_tests`, `extract_yaml_block`, `definition_error`, `pipeline_warnings`, `run_tests_from_file(path, *, dry_run=False, only=None, variables=None, refuse=None, extra_expect_keys=())` returning `(results, exit_code)`, `update_execution_table`, `head_sha`, `stamp_run_at`, `tests_freshness`. Reason: the seam contract a consumer's call sites are repointed against; a changed name or default breaks them silently.
2. **A definition that cannot run is reported, never a traceback** - no yaml block, yaml that does not load (the file line and column named), no non-empty `tests:` list, an entry that is not a mapping, a row without a `name` or `command` string, a name used twice: the run prints the reason and exits 1. Reason: one answer to "can this definition run?" for every reader.
3. **A broken row never runs** - an unknown row key, an empty `expect`, an unknown expect key, a wrongly shaped expect value, a non-number `timeout`, the unfilled template row `R1_placeholder` and a caller's refusal each fail the row before execution. Reason: a dead check must have no side effect, and a typo must not pass with its assertions dead. The door and the completion gate pass no `extra_expect_keys` and no refusal: an Epic with an expect key of its own reads that key as unknown there - the known limit until a door-side registration exists.
4. **Two frames, fail closed** - the default frame is `/bin/sh` with `set -e`; a file with a top-level `pipefail: true` runs `/bin/bash` with `set -eo pipefail`. A row runs as `[shell, "-c", script]` (on Windows the `sh` / `bash` on PATH). The lint names each row of a file without pipefail whose command carries an unquoted pipe. Reason: sh returns the last line's exit, so a red leg followed by an echo would pass.
5. **The timeout is per row** - `expect.timeout` seconds, default 60; a fired timeout names the limit and the elapsed time. Reason: the elapsed time separates a slow row from a hung one.
6. **The cwd is the tree root** - a tests file under `_grid4d/` runs its rows from the `_grid4d` parent, whatever the caller's cwd; `expect.cwd` overrides it, relative against the root, absolute as given; a file with no `_grid4d` anchor inherits the caller's cwd. Reason: the same file must produce the same environment from any directory.
7. **Variables are a literal replacement** - the engine's `{workspace}` (the workspace root) and `{wiki}` (the `_grid4d` anchor), then the caller's mapping, which may add names and override these two; an unknown `{name}` stays as written, shell `${x}` and awk `{print}` survive. Reason: a format call would break every brace a shell command carries.
8. **The caller's refusal sees the expanded command** - `refuse(command, spec)` receives the row's command after the expansion and before the frame prefix, and returns a message (the row fails with it, unrun) or `None`. The base carries no refusal list of its own. Reason: what a consumer refuses (its own channels, its own commands) is the consumer's method, not the format.
9. **The judges** - `exit_code` (default 0), `stdout_contains`, `stdout_not_contains`, `stderr_contains`, `stderr_not_contains` (each a single string), `file_exists` (a path, variables expanded), `file_contains` (a mapping of `path` and `content`); the known keys are these plus `timeout` and `cwd`, widened by `extra_expect_keys`. A failure message carries the first and the last captured output lines; an exit 127 names the missing interpreter. Reason: the message formats are pinned by the documents that quote them.
10. **The table records the run, the stamp names its head** - each row's cell flips to ✅ or ❌ with the date, a row with no table row gets one after the last, and `Run at <sha>` names the HEAD of the checkout at the run; the file is written only when something changed. `tests_freshness` reads `stale` when tracked or untracked files outside the story's own four documents changed since that sha. Reason: a table is evidence only for the tree it ran on.
11. **Dry run and selection** - `dry_run` lists the rows and executes nothing (the file untouched); `only` runs the named rows only. Reason: inspecting a file must not run it.

## Template

| Path | Purpose |
|------|---------|
| `src/ahabase/story_tests/__init__.py` | the frozen surface, re-exported |
| `src/ahabase/story_tests/spec.py` | `TestSpec`, `TestResult`, `parse_tests` and the per-row problems |
| `src/ahabase/story_tests/definition.py` | `extract_yaml_block`, `definition_error`, `pipeline_warnings` |
| `src/ahabase/story_tests/command.py` | the variable expansion, the two frames, the argv a frame runs |
| `src/ahabase/story_tests/context.py` | the `_grid4d` anchor, the cwd, the failure detail, the 127 hint |
| `src/ahabase/story_tests/expectations.py` | the judges and the known keys |
| `src/ahabase/story_tests/table.py` | the Execution table flip, `head_sha`, `stamp_run_at`, `tests_freshness` |
| `src/ahabase/story_tests/engine.py` | `run_test`, `run_tests_from_file` |
| `src/ahabase/cli_story.py` | the door: `ahabase story test <file> [--dry-run] [--only a,b]` |
| `tests/test_story_tests.py` | every surface name and behavior, "not run" measured by a marker file |
| `tests/test_story_tests_mutants.py` | a mutant per guarantee, run on a copy of the source; the harness's own red control |

## Structure

| Section | Required |
|---------|:--------:|
| Overview | ✅ |
| Rules | ✅ |
| Template | ✅ |
| Structure | ✅ |
| Example | ✅ |
| Related | optional |

## Example

A story's tests file with a row `command: "{cli} status"` and `expect: {stdout_contains: active}`: a consumer calls `run_tests_from_file(path, variables={"{cli}": "/opt/tool"}, refuse=its_guard)`; the row's command reaches `its_guard` as `/opt/tool status`, runs under `/bin/sh -c "set -e\n/opt/tool status"` from the tree root, passes when `active` is in its stdout, and the table reads `| R1 | ✅ | <date> |` above `Run at <head>`. Through the door alone, `ahabase story test path` runs the same file with the engine's two variables - an unknown `{cli}` stays literal and the row reads red by its own exit.

## Related

- [ontology-story-blueprint](ontology-story-blueprint) - the concept: the tests attribute of a story
- [implementation-story-lifecycle-blueprint](implementation-story-lifecycle-blueprint) - the lifecycle whose completion runs these rows

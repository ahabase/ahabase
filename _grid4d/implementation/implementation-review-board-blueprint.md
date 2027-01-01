# ahabase Review Board Blueprint

> The review round read from a chat journal: each seat's latest request, the verdict that answers it, the commit both name and the delta to the story tip - `ahabase review board` and `ahabase review wait`.

**Implements:** [ontology-review-blueprint](ontology-review-blueprint), [ontology-door-blueprint](ontology-door-blueprint)
**Story:** [AHA-0044](AHA-0044)
**Code:** review, cli_review

## Overview

The first part of the review fabric in the base (capability map rows 11 and 13). The board is carried from the method's digest as it runs in practice: the same functions, the same records, the same lines, proven identical over a whole journal before the move (AHA-0044 R4). The base reads only; sending requests and verdicts, and the team log, are later rows.

## Rules

1. **Pure over rows** - `verdict_board` and its helpers take the journal's rows and return records; the only side effect is the read-only git probe of `delta_classes`. Reason: every reading is testable on a fixture.
2. **The loader keeps chat rows and skips torn lines** - `load_journal` reads UTF-8, keeps `type: chat` rows in file order, skips a line that is not JSON, and reads a missing file as empty. It writes nothing. Reason: a journal is appended by writers that may be cut mid-line.
3. **The tip field wins** - a row's commit is its 40-hex `tip` field; the text rule is the fallback, and a story tip taken from text is labelled `(tip from text)`. Reason: a row may quote an old sha from history.
4. **One request, one answer** - a verdict answers a seat's latest request when it comes after it or names its commit, and `_names_older_request` is false: the reply id decides first, then the reply seq in the namespace the verdict names (`reply_to_installation`, else its sender). Reason: a late verdict of an older round must not close a newer one.
5. **Named seats are the round** - `--seats` names the round outright; a named seat with no visible request answers with a verdict at or after the story's newest request. Without `--seats` the board holds the asked seats plus every seat that sent a verdict after the newest request. Reason: a round may be routed through another instance.
6. **Unknown stays unknown** - a delta whose commits the repository lacks renders as unknown; an unknown request commit is marked. Reason: a stale clone must never answer "no delta".
7. **The journal is named** - the door reads `--journal PATH`, or `collab-chat.jsonl` in the data directory of `--epic`; without either it is a usage error (exit 2). Reason: the base names no method's store by default.
8. **The wait's exit** - `wait` exits 0 only when every seat of the round answered; a `changes` or `rejected` verdict, or the deadline, exits 1. `board` exits 0 once printed. Reason: a script gates on the answer, not on the text.

## Template

| Path | Purpose |
|------|---------|
| `src/ahabase/review.py` | `load_journal`, `commit_of`, `same_commit`, `story_tip`, `verdict_board`, `sha_known`, `delta_classes`, `board_lines`, `wait_state`, `wait_verdicts` |
| `src/ahabase/cli_review.py` | the `review` group: `board` and `wait` |
| `tests/test_review.py` | each branch on fixture rows, the door's exit codes |
| `tests/test_review_mutants.py` | a mutant per guarantee, killed on a copy of the source, and the harness's surviving-mutant control |
| `tests/test_review_parity.py` | the cold parity against the recorded reference, a planted difference per dimension |
| `tests/fixtures/review-journal.jsonl`, `tests/fixtures/review-reference.json` | the synthetic journal, one story per scenario, and the proven digest's recorded readings over it |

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

```
$ ahabase review wait --story AHA-0043 --seats 7129afc2,2f905e3d --epic <epic> --timeout 0
wait AHA-0043: all-answered
  2f905e3d: asked in home-6549 (7dc90d3e) at 404df7c0 - approved in home-6556 (2f905e3d) at 404df7c0 (1 earlier request(s) superseded)
  7129afc2: asked in home-6548 (7dc90d3e) at 404df7c0 - approved in home-6551 (7129afc2) at 404df7c0 (1 earlier request(s) superseded)
```

## Related

- [ontology-review-blueprint](ontology-review-blueprint) - the concept read here
- [implementation-ahabase-development-capability-map](implementation-ahabase-development-capability-map) - rows 11 and 13

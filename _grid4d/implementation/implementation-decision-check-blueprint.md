# ahabase Decision Check Blueprint

> The structural check of every ask to the Human: a story's Decisions block, parsed and held to the shape of a decision ask by `ahabase validate`, and the history of every answered ask generated from the same entries.

**Implements:** [ontology-decision-blueprint](ontology-decision-blueprint), [ontology-competence-boundary-blueprint](ontology-competence-boundary-blueprint) - within [implementation-grid4d-format-core-blueprint](implementation-grid4d-format-core-blueprint)
**Story:** [AHA-0038](AHA-0038), [AHA-0039](AHA-0039) (the picture), [AHA-0045](AHA-0045) (the history and the precedent)
**Code:** decision, decision_history

## Overview

The software side of the [Competence Boundary](ontology-competence-boundary-blueprint) for the Human side's record: the LLM writes each ask as a `D-<n>` entry of the story's `### Decisions` block, the Human answers, and `ahabase validate` checks the entry's shape. The check is a fold of the format core: its findings carry the rule `decision` beside the format's other rules, at the story document's path.

The same entries, read across every story document of the Epic, make the [decision history](implementation-ahabase-decision-history): each answered ask under the capabilities it concerns, so that the LLM finds an earlier answer to the same question before it asks again.

## Rules

1. **The shape, never the judgement** - The check verifies presence and form: the situation and its picture, a question ending in '?', at least two options each naming what it enables, excludes and obliges, an answer that names an option and carries a date, the paths it changed, a supersession that resolves. Whether the question hides its answer, whether the picture is minimal, at the coarsest level where the options differ and evidenced, and whether the consequences differ materially stay with review and the Human. Reason: what software can validate it must validate - and nothing more.
2. **Identical consequences are a lint** - Two options whose consequence text is identical (case and whitespace folded) are flagged: an ask whose options lead to the same place is not asked. Reason: the only part of the meaningfulness rule that is deterministic.
3. **An open ask is not a defect until completion** - An entry with no answer is an ask still waiting; it becomes a finding when the story's `**Status:**` is `completed` (the exact value the story lifecycle reads). Reason: a story records its asks while they are open.
4. **Changed paths exist** - Every backticked path in `Changed` is relative, stays inside the Epic's root and exists there; `none` is the explicit empty answer. Reason: an answer that changed nothing nameable is said so, not left blank.
5. **Active stories only** - The check runs over the story documents the format core structure-checks; `story/history/` is exempt, as for sections. Reason: archived stories predate the block.
6. **Comments and fences are skipped** - The pattern's guidance rides an HTML comment inside the block; fenced code blocks may show an example. Both (backtick or tilde fences) are removed from the whole document before the block's start and end are sought, so a heading-like line inside them neither starts or ends the block nor reads as an entry. Only the first `### Decisions` block of a document is checked. Reason: the guidance must not be read as an entry, nor hide the entries after it.
7. **The situation carries a picture** - The Situation field's lines hold a markdown table (a delimiter row - dash cells with at least one pipe, outer pipes optional - under a row of the same cell count), a closed fenced block (an opening line and a later closing line of the same marker, at least as long) or an image link that resolves, from the story document's folder, to a file inside the Epic; the picture is indented under the Situation bullet, because a line at column 0 ends the entry's fields. A completed story is not re-judged for it. Reason: a picture is the part of an ask the shape let through (AHA-0039 D-1 was first asked without one); a record keeps its text, because a picture drawn into an old ask afterwards would claim it was seen before the answer.

8. **A new ask names its precedent and its concerns** - An entry of a story that is not completed carries `**Precedent:**` (`<STORY> D-<k>` or `D-<k>` of an entry already answered other than itself - earlier is the answer, not the number or the ask date - or `none`) and `**Concerns:**` (capabilities the index defines - an Epic whose index defines none has no key to group by and names none); `validate` reports a missing field, a precedent that is no earlier entry or is still open, and an undefined capability. Whether the earlier entry is the same question stays with the LLM. Reason: the Human, 2027-01-01 - an answered decision is the default next time (AHA-0045 D-2 A).
9. **The history is grouped by capability** - Every entry of every story document, active and archived, the Epic's and each subepic's, is one record; the history lists it under each capability it concerns, under the capabilities index's headings, by answer date. A completed story's entry is a frozen record, so the history document's `## Classification` declaration carries its capabilities in a fenced `yaml` block; an entry classified in both places, nowhere, or with an undefined capability is a finding, and a section without a readable fence is refused like unbalanced markers. Reason: the LLM reads one group, not the whole history (AHA-0045 D-3 A).

## Template

| Path | Purpose |
|------|---------|
| `src/ahabase/decision.py` | `block(text)` (the block body), `entries(body)` (the parsed `D-<n>` entries), `check(text, root, story_folder, completed)` (the shape violations) |
| `src/ahabase/decision.py` | `history(grid)` (one `Record` per entry, each successor linked back), `check_links(...)` (the precedent and the concerns of an open story's entries) |
| `src/ahabase/decision_history.py` | `expected(epic)` (the generated history per history document), `classification(text, source)`, `build(...)`, the findings |
| `src/ahabase/grid4d.py` | `_check_decisions` folds the violations into `validate` as `decision` findings |
| `src/ahabase/cli_transparency.py` | `ahabase projection` writes the history; `--check` and `verify` find it stale |
| `src/ahabase/patterns/story.md` | the `### Decisions` subsection under Notes, with the form and the meaningfulness rule in its comment |
| `tests/test_decision.py` | each finding, positive and negative |
| `tests/test_decision_history.py` | each record field, each finding of the precedent, the concerns and the classification, the projection |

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

[AHA-0038](AHA-0038) D-1 is the first entry the check held: its first draft wrote the changed paths inside the Answer line, and `ahabase validate` reported `D-1: answered but says nothing of what it changed`. [AHA-0039](AHA-0039) D-1 is the first entry held to the picture: its option matrix is indented under the Situation bullet, with its evidence numbered below the table.

## Related

- [ontology-decision-blueprint](ontology-decision-blueprint) - the concept whose shape is checked
- [implementation-grid4d-format-core-blueprint](implementation-grid4d-format-core-blueprint) - the validator this check folds into
- [implementation-ahabase-decision-history](implementation-ahabase-decision-history) - the generated history

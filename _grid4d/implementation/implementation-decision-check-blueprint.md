# ahabase Decision Check Blueprint

> The structural check of every ask to the Human: a story's Decisions block, parsed and held to the shape of a decision ask by `ahabase validate`.

**Implements:** [ontology-decision-blueprint](ontology-decision-blueprint), [ontology-competence-boundary-blueprint](ontology-competence-boundary-blueprint) - within [implementation-grid4d-format-core-blueprint](implementation-grid4d-format-core-blueprint)
**Story:** [AHA-0038](AHA-0038), [AHA-0039](AHA-0039) (the picture)
**Code:** decision

## Overview

The software side of the [Competence Boundary](ontology-competence-boundary-blueprint) for the Human side's record: the LLM writes each ask as a `D-<n>` entry of the story's `### Decisions` block, the Human answers, and `ahabase validate` checks the entry's shape. The check is a fold of the format core: its findings carry the rule `decision` beside the format's other rules, at the story document's path.

## Rules

1. **The shape, never the judgement** - The check verifies presence and form: the situation and its picture, a question ending in '?', at least two options each naming what it enables, excludes and obliges, an answer that names an option and carries a date, the paths it changed, a supersession that resolves. Whether the question hides its answer, whether the picture is minimal, at the coarsest level where the options differ and evidenced, and whether the consequences differ materially stay with review and the Human. Reason: what software can validate it must validate - and nothing more.
2. **Identical consequences are a lint** - Two options whose consequence text is identical (case and whitespace folded) are flagged: an ask whose options lead to the same place is not asked. Reason: the only part of the meaningfulness rule that is deterministic.
3. **An open ask is not a defect until completion** - An entry with no answer is an ask still waiting; it becomes a finding when the story's `**Status:**` is `completed` (the exact value the story lifecycle reads). Reason: a story records its asks while they are open.
4. **Changed paths exist** - Every backticked path in `Changed` is relative, stays inside the Epic's root and exists there; `none` is the explicit empty answer. Reason: an answer that changed nothing nameable is said so, not left blank.
5. **Active stories only** - The check runs over the story documents the format core structure-checks; `story/history/` is exempt, as for sections. Reason: archived stories predate the block.
6. **Comments and fences are skipped** - The pattern's guidance rides an HTML comment inside the block; fenced code blocks may show an example. Both (backtick or tilde fences) are removed from the whole document before the block's start and end are sought, so a heading-like line inside them neither starts or ends the block nor reads as an entry. Only the first `### Decisions` block of a document is checked. Reason: the guidance must not be read as an entry, nor hide the entries after it.
7. **The situation carries a picture** - The Situation field's lines hold a markdown table (a delimiter row - dash cells with at least one pipe, outer pipes optional - under a row of the same cell count), a closed fenced block (an opening line and a later closing line of the same marker, at least as long) or an image link that resolves, from the story document's folder, to a file inside the Epic; the picture is indented under the Situation bullet, because a line at column 0 ends the entry's fields. A completed story is not re-judged for it. Reason: a picture is the part of an ask the shape let through (AHA-0039 D-1 was first asked without one); a record keeps its text, because a picture drawn into an old ask afterwards would claim it was seen before the answer.

## Template

| Path | Purpose |
|------|---------|
| `src/ahabase/decision.py` | `block(text)` (the block body), `entries(body)` (the parsed `D-<n>` entries), `check(text, root, story_folder, completed)` (the shape violations) |
| `src/ahabase/grid4d.py` | `_check_decisions` folds the violations into `validate` as `decision` findings |
| `src/ahabase/patterns/story.md` | the `### Decisions` subsection under Notes, with the form and the meaningfulness rule in its comment |
| `tests/test_decision.py` | each finding, positive and negative |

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

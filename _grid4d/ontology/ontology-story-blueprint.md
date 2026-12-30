# Story Blueprint

> The atomic increment of an Epic's change: one unit where requirements are stated, success is measured, and the decisions asked of the Human are recorded.

**Ontology:** [00-ahabase-ontology-index](00-ahabase-ontology-index) → Knowledge structure → Story
**Placement:** base - layer 1: a document set with a declared identity, status and branch binding, all of which software verifies
**State:** implemented in part - mint, status and complete run locally in the consumer's repository (`ahabase story`, AHA-0030); the decision block and its check land with AHA-0038
**Story:** [AHA-0030](AHA-0030), [AHA-0038](AHA-0038)

## Overview

**Story** = the atomic increment of an [Epic's](AHABASE) change. Every change to an Epic rides a story: its requirements say what changes, its tests say how success is measured, and its [Decisions](ontology-decision-blueprint) record what the LLM asked the Human on the way. The state of a story is its document; nothing about it is stored beside the tree.

## Attributes

- **Identity** - `<PREFIX><number>`: the prefix is the def file's `**StoryPrefix:**` declaration, the number is the next free one, derived by scanning `story/`, `story/history/` and the live story worktrees; a number is never reissued.
- **Status** - the `**Status:**` line of the story document: `in_progress` while the work runs, `completed` once the completion has merged it.
- **Type** - the `**Type:**` line; `default` is the package's type.
- **Document set** - the story document `<STORY>.md`, the tests `<STORY>-tests.md` and the knowledge map `<STORY>-knowledge-map.md`, minted together from the resolved pattern templates.
- **Sections** - the `##` headings of the resolved story pattern: Goal, Requirements, Acceptance Criteria, Notes, References. Notes holds the `### Decisions` block.
- **Tests** - the `## Definition` yaml rows of `<STORY>-tests.md` (a `name`, a `description`, a `command`, an `expect` block; a file-level `pipefail: true`) and their `## Execution` table: a run flips each row's cell and stamps `Run at <head>`, the commit the run saw; a table whose tree changed since that commit reads stale.
- **Branch and worktree** - `feature/<STORY>-<short-desc>`, checked out in `<workspace>/_worktrees/<repo>/<STORY>`, outside the repository.
- **Window** - completed sets beyond the def file's `**StoryHistoryKeep:**` window move to `story/history/`; archived, never deleted.

## Relations

- **part_of** → [Grid4d](ontology-grid4d-blueprint) - a story set is a document set named by the format's story grammar
- **contains** → [Decision](ontology-decision-blueprint) - the asks put to the Human inside the story, numbered D-1, D-2, ...
- **bounded_by** → [Competence Boundary](ontology-competence-boundary-blueprint) - the LLM writes the story, software checks it, the Human decides what the story asks

## Constraints

- **Every change rides a story** - no change to an Epic outside one.
- **The document is the state** - status, type and identity are read from the document and the tree; no counter, registry or state file holds them.
- **Complete refuses before it writes** - a dirty worktree, an incomplete set, a root off the main branch or a dirty root is refused before any write; a conflicted merge is aborted with the worktree and the branch intact.
- **Decisions live in the story that asked them** - an ask that decides the story's own course is recorded in its Decisions block; an ask made before the story existed is carried as D-1 with its original date.

## Example

[AHA-0038](AHA-0038) is a story set minted by the grammar; its Notes carry D-1, the ask that shaped it, made before the story existed.

## Related

- [ontology-grid4d-blueprint](ontology-grid4d-blueprint) - the format that names the story set
- [ontology-decision-blueprint](ontology-decision-blueprint) - the record of an ask inside a story
- [ontology-competence-boundary-blueprint](ontology-competence-boundary-blueprint) - who decides, who checks, who writes

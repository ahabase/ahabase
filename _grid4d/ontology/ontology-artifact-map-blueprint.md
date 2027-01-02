# Artifact Map Blueprint

> A story's record of the files it changed - its blast radius, derived from its own commits at completion, never written by hand.

**Ontology:** [00-ahabase-ontology-index](00-ahabase-ontology-index) → Knowledge structure → Artifact Map
**Placement:** base - the record is structure that software derives from git; judging a blast radius is a method's
**State:** implemented - written by `ahabase story complete` into the mark commit (AHA-0048)
**Story:** [AHA-0048](AHA-0048)

## Overview

**Artifact Map** = the fourth document of a [Story's](ontology-story-blueprint) set, `<STORY>-artifact-map.md`: one row per file the story changed, in one of two sections - **Artifacts** (every file that is not a `.md`: code, tests, configuration) and **Knowledge** (every `.md`). It answers "what did this story touch" - the trace from a story to its blast radius, beside the [Knowledge Map's](ontology-knowledge-map-blueprint) trace to the knowledge it stood on. Git is its only source: the story's own commits, so what a session left untracked, what another session did in its own tree and what a regeneration rewrote never enter it. It is written once, at completion, when the story's commits are final.

## Attributes

- **Row** - ``- `<path>` (+<added> -<deleted>)``: the file's path in the repository and its lines summed over the story's commits; a binary file reads `(binary)`
- **Section** - Artifacts or Knowledge, by the file's extension; a section with no row is left out
- **Story commit** - a commit whose subject names the story (the same convention the knowledge map reads); a merge and the completion's own mark commit are not the story's work
- **Net state** - a path is judged by its last change: a file the story created and whose last change is a deletion leaves no row; a file it created again is at the tip and keeps its row; a file that existed before the story and that it deleted keeps its row; a rename is the deletion of one path and the creation of another

## Relations

- **part_of** → [Story](ontology-story-blueprint) - the fourth document of the story set
- **complements** → [Knowledge Map](ontology-knowledge-map-blueprint) - the knowledge map says what the story used and wrote as knowledge; the artifact map says every file it changed
- **bounded_by** → [Trust Zone](ontology-trust-zone-blueprint) - a row names a path of the story's own repository only

## Constraints

- **Written by software only** - the completion writes it; nobody edits it.
- **Git is the only source** - nothing that is not in the story's commits reaches the map: no untracked file, no other session's tree, no regenerated store.
- **The same bytes every time** - the rows are sorted by path, the counts come from the commits; a re-run over the same commits writes nothing.
- **The record is not the judgement** - the base records what a story changed; weighing the blast radius is a method's.

## Example

A story adds `src/tool.py` over two commits (three lines, then one changed and one added), edits a blueprint and removes a scratch file it had added; a `chore:` commit in the same branch adds another file. The map reads:

- Artifacts: ``- `src/tool.py` (+5 -1)`` - summed over both story commits
- Knowledge: the blueprint's row and the story's own documents
- no row for the scratch file (created, then deleted) and none for the `chore:` file (not the story's commit)

## Related

- [implementation-artifact-map-blueprint](implementation-artifact-map-blueprint) - how it is written
- [ontology-knowledge-map-blueprint](ontology-knowledge-map-blueprint) - the story's other record
- [ontology-story-blueprint](ontology-story-blueprint) - the set it belongs to

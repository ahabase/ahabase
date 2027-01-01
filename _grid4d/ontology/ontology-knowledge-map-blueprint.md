# Knowledge Map Blueprint

> A story's record of the knowledge it used: what it consumed, what it updated, what it created - written as the work happens and completed from git, never by hand.

**Ontology:** [00-ahabase-ontology-index](00-ahabase-ontology-index) → Knowledge structure → Knowledge Map
**Placement:** base - the record is structure that software writes and checks; evaluating what a story used is a method's
**State:** implemented - the agent hook `ahabase story record` and the completion's rows from git (AHA-0047)
**Story:** [AHA-0047](AHA-0047)

## Overview

**Knowledge Map** = the third document of a [Story's](ontology-story-blueprint) set, `<STORY>-knowledge-map.md`: one row per knowledge document the story touched, in one of three sections - **Consumed** (read), **Updated** (changed), **Created** (new). It answers "which knowledge did this story stand on, and which did it change" - the trace from a story back to its knowledge. Two sources write it: the agent session's tool events while the story is worked (what was read can only be seen there), and the story's own commits at completion (what was written cannot be missed there, whatever tool wrote it). The map is never edited by hand: a hand edit races the writers, and a record a person keeps is a record that drifts.

## Attributes

- **Row** - `- [Name](Name) (Kind)`: the document's name as a wiki link and its kind
- **Action** - the section a row sits in: Consumed, Updated or Created, ranked in that order; a row sits in its strongest action (a read then an edit is an edit; the first write is the ceiling)
- **Kind** - Rule (a `-blueprint` or `-mapping`), Check (a `-tests`), Generated (a page under `_generated/`), Entry (everything else)
- **Recordable document** - a `.md` under `_grid4d/` of the story's own repository, present in the story's tree; never the story's own document or a story map
- **Frozen** - a completed story's map records nothing more

## Relations

- **part_of** → [Story](ontology-story-blueprint) - the third document of the story set
- **bounded_by** → [Trust Zone](ontology-trust-zone-blueprint) - a row names a document of the story's own repository only; another repository's knowledge never enters
- **run_by** → [Door](ontology-door-blueprint) - `ahabase story record`, the agent hook's entry

## Constraints

- **Written by software only** - the hook and the completion write it; nobody edits it.
- **One repository** - a document of another repository is never recorded, whatever the session read.
- **Every row resolves** - a row names a document the story's tree holds (a generated page excepted: it is declared by its kind), so the map passes the link check where it lives.
- **Consumed is seen, never derived** - git cannot tell what was read; Created and Updated are derived from the story's commits at completion, so a document written outside the agent's tools is still recorded.
- **The record is not the judgement** - the base records what a story used; weighing it is a method's.

## Example

A session reads `ontology-story-blueprint`, edits `implementation-story-lifecycle-blueprint` and writes a new concept with a shell heredoc; the map reads:

- Consumed: `- [ontology-story-blueprint](ontology-story-blueprint) (Rule)` - from the hook
- Updated: `- [implementation-story-lifecycle-blueprint](implementation-story-lifecycle-blueprint) (Rule)` - from the hook
- Created: the new concept's row - from git at completion, because no file tool wrote it

## Related

- [implementation-knowledge-map-blueprint](implementation-knowledge-map-blueprint) - how it is written
- [ontology-story-blueprint](ontology-story-blueprint) - the set it belongs to

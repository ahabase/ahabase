# ahabase Development Capability Map

> What developing ahabase itself needs, capability by capability, and whether the base provides it: the map the next stories pick from, so that each one makes the base carry more of its own development.

**Implements:** [ontology-capabilities-index](ontology-capabilities-index) - the vocabulary each provided row names
**Story:** [AHA-0040](AHA-0040), [AHA-0041](AHA-0041) - rows 6, 15 and 16

## Overview

A story of this Epic runs from the mint to the release: it is written, tested, reviewed by other seats, completed, released and pushed. Every step uses a capability. This map lists the capabilities that development uses and says, for each one, whether the base provides it today. It holds only the base's side - what the development needs and what the base covers. Where a missing capability is supplied in the meantime is not a fact of the base, so the map does not state it.

Each row carries a coverage word and a priority row:

- **provided** - the base carries the capability; the row names it in the [ontology-capabilities-index](ontology-capabilities-index).
- **partial** - the base carries part of it; the row says which part is missing.
- **missing** - the base carries none of it.

The priority row is the row of [AHABASE-Priorities](AHABASE-Priorities) that the capability serves. "none" means that no row names it yet.

Use is the frequency class measured in the stories that developed this map (AHA-0040's Notes carry the census): **every story**, **every review** (every round of every seat), **every push**, or **occasional**.

## Map

### Writing and checking a story

| # | Capability | Use | Coverage | Base capability | Priority row |
|---|---|---|---|---|---|
| 1 | Mint a story: number, worktree, branch, story set | every story | provided | story-lifecycle | 8 |
| 2 | Validate the knowledge tree: folders, identity, naming, decision shape | every story | provided | grid4d-format | 3 |
| 3 | Verify lineage, capability vocabulary and inward links | every story | provided | lineage-validation, capability-vocabulary, link-containment | 3, 4 |
| 4 | Validate a document against its pattern as it is written | every story | partial - the tree is validated on demand, not on every write | grid4d-format | 3 |
| 5 | Record the knowledge a story consumes into its knowledge map | every story | missing | - | 8 |
| 6 | Run a story's test rows, fill the Execution table, stamp the head | every story | provided | story-test-runner | 8 |
| 7 | A Status-line vocabulary for issues and ideas | every story | missing | - | 3 |

### Reviewing a story

| # | Capability | Use | Coverage | Base capability | Priority row |
|---|---|---|---|---|---|
| 8 | Chat between seats: send, list, show, read, digest, watch | every review | missing | - | 5 |
| 9 | Review requests and verdicts bound to a tip | every review | missing | - | 5 |
| 10 | The story team log: join a seat with its role | every review | missing | - | 4, 5 |
| 11 | Review seats derived from the chat log | every review | missing | - | 5 |
| 12 | Session presence and liveness | every review | missing | - | 5 |
| 13 | The board of open asks | occasional | missing | - | 5 |

### Completing and releasing a story

| # | Capability | Use | Coverage | Base capability | Priority row |
|---|---|---|---|---|---|
| 14 | Complete: mark, merge, archive beyond the window, remove the worktree | every story | provided | story-lifecycle | 8 |
| 15 | The completion gate: test rows run, story set present, trees clean | every story | provided | story-lifecycle, story-test-runner | 8 |
| 16 | Validate the tree as the archive will leave it, before completing | every story | provided | story-lifecycle | 8 |
| 17 | Release: the version tag, the hosted release, the push | every story | partial - the tag reads `v<STORY>`, no release, no push | story-lifecycle | 8 |
| 18 | The artifact map of a completed story | every story | missing | - | 8 |
| 19 | The cold run on a clean export before a public push | every push | missing - run by hand | - | 4 |
| 20 | Git credentials for pushes from the safe | every push | provided | secrets-door | 1 |
| 21 | The pre-push guard: the pinned remote must match the push URL | every push | missing | - | 4 |

### Working sessions

| # | Capability | Use | Coverage | Base capability | Priority row |
|---|---|---|---|---|---|
| 22 | The session start: status and the recovery pack after a compaction | every story | missing | - | none |
| 23 | The stop panel: what the story waits for and what it is ready for | every story | missing | - | none |
| 24 | Workspace sync and projections | occasional | partial - only the ontology map of the index | ontology-projection | 7 |
| 25 | Sensor readings of the instance at completion | every story | missing | - | none |
| 26 | Wiki publishing | occasional | provided | wiki-publishing | - |
| 27 | Model access paths | occasional | provided | llm-paths | 2 |

## Reading the map

The base provides 10 of the 27 rows and part of 3 more. The review fabric, rows 8 to 13, is the largest missing block and the one used most: every round of every seat sends, lists and reads chat. Priority row 5 names it.

Three rows have no priority row: the session start, the stop panel and the sensor readings. They are inputs to the Human's next priorities, not rankings this map sets.

A row changes when a story changes the base: a story that makes a capability provided updates its row and names the capability in the index.

## Related

- [ontology-capabilities-index](ontology-capabilities-index) - the capabilities the provided rows name
- [AHABASE-Priorities](AHABASE-Priorities) - the rows the capabilities serve
- [implementation-story-lifecycle-blueprint](implementation-story-lifecycle-blueprint) - rows 1, 14, 15, 16 and 17
- [AHA-0040](AHA-0040) - the story that drew the map, with the census behind each Use cell

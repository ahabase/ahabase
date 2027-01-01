# Review Blueprint

> Another seat judges a story at a named commit: a request asks, a verdict answers, and the round is read from the journal rows - never from prose.

**Ontology:** [00-ahabase-ontology-index](00-ahabase-ontology-index) → Collaboration → Review
**Placement:** base - the rows of a round and their reading; how to review well is method
**State:** implemented in part - the reading lands with AHA-0044 (`ahabase review board / wait`); sending requests and verdicts, and the team log that names a story's seats, are not yet in the base
**Story:** [AHA-0044](AHA-0044)

## Overview

**Review** = a seat other than the author judges a story's work at one commit. The author sends a **request** to each reviewing seat; the seat answers with a **verdict** carrying an outcome. One round is the set of seats asked for one commit; a newer commit starts a new round, and the earlier requests of a seat at other commits are superseded, not open.

The rows of a round are chat rows in a journal (one JSON object per line). The base reads them; which transport wrote them is not part of the concept. Request, verdict and outcome are this concept's vocabulary, not concepts of their own.

## Attributes

- **Request** - a row of kind `review-request` (or `needs-action`, an ask with a deadline) addressed to one seat (`to_session`), in one story (`story`), naming a commit.
- **Verdict** - a row of kind `review-verdict` (or `approval`) from the seat, in the same story, with an **outcome**: `approved`, `changes` or `rejected`. An `approval` reads as approved.
- **Commit** - the commit a row names: its 40-hex `tip` field when present, otherwise the commit its text names (a full sha, or a short one the row announces as the tip).
- **Seat** - the reviewing session, by the first eight characters of its id.
- **Story tip** - the newest commit the asking seats named in the story; a verdict at another commit shows the delta from its commit to the tip, by class (src, tests, md).
- **State** of a seat in the round - `verdict`, `replied, no verdict` or `asked, silent`.

## Relations

- **judges** → [Story](ontology-story-blueprint) - a round reviews one story's work at one commit
- **run_by** → [Door](ontology-door-blueprint) - the board and the wait are read through `ahabase review`
- **bounded_by** → [Competence Boundary](ontology-competence-boundary-blueprint) - software reads the round; the seat judges; the Human decides what the verdicts allow

## Constraints

- **The decider is another seat** - a verdict is rendered by a session other than the author's.
- **A verdict answers one request** - it answers a seat's latest request when it comes after it or names its commit, and its reply target is not an earlier request. A late verdict of an older round never answers a newer one.
- **The outcome is stated** - a verdict without an outcome still reads as a verdict, but only `changes` or `rejected` stop a wait early; `approved` from every seat of the round ends it.
- **An unknown commit is unknown** - a delta that cannot be computed in the repository at hand reads as unknown, never as "no delta".
- **Read the rows, not the prose** - what a round holds is derived from the rows each time; nothing of the derivation is stored.
- **Base and method** - the rows and their reading are base. How a seat reviews (re-running suites, counting findings, what an approval permits) is method.

## Example

[AHA-0043](AHA-0043), read by the board on the development machine:

| Seat | Request | Verdict | Superseded |
|---|---|---|---|
| 2f905e3d | home-6549 at 404df7c0 | approved, home-6556, at 404df7c0 | 1 |
| 7129afc2 | home-6548 at 404df7c0 | approved, home-6551, at 404df7c0 | 1 |

Every seat answered its latest request, so the wait reads `all-answered`.

## Related

- [ontology-story-blueprint](ontology-story-blueprint) - the story a round reviews
- [implementation-review-board-blueprint](implementation-review-board-blueprint) - the reading in code

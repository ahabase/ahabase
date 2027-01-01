# Decision Blueprint

> The record of one ask the LLM puts to the Human inside a task: a picture, one question, options that each carry their consequences, and the Human's answer.

**Ontology:** [00-ahabase-ontology-index](00-ahabase-ontology-index) → Knowledge structure → Decision
**Placement:** base - the shape of the record and its structural check; the craft of deciding well is method
**State:** defined - the shape lands in the story pattern with AHA-0038; the structural check lands with the same story
**Story:** [AHA-0038](AHA-0038), [AHA-0045](AHA-0045)

## Overview

**Decision** = one ask the LLM puts to the Human while working on a task, recorded where its consequences land. It exists so that every choice the Human makes is systematic and transparent: the Human sees what is asked and what follows from each answer, and anyone reading the story later sees why it went the way it did.

Not every choice is a Decision. An ask is legitimate only when the consequences differ between the options. When they do not, the LLM decides by the current implementation and says so in the story's Notes; nobody is asked.

Setup scoped to a task (how review runs, which session does what) is part of the task's brief, not a Decision.

## Attributes

A Decision is one `D-<n>` entry of a story's `### Decisions` block, numbered within the story:

- **Situation** - one small picture at the coarsest level where the options differ. In a terminal it is a table of option -> consequences; a diagram is used only when the question is about structure (dependencies, sequence).
- **Question** - one sentence that does not contain the answer.
- **Options** - at least two, each with a neutral name and its **Consequences**:
  - **enables** - what becomes possible;
  - **excludes** - what it rules out or defers;
  - **obliges** - what the team must do because of it.
- **Answer** - the chosen option, who answered, the date, and **Changed** - the paths in the tree the answer changed (any existing path, code included).
- **Supersedes** - optional, `D-<k>` or `<STORY> D-<k>`: the earlier Decision this one replaces.
- **Precedent** - `D-<k>`, `<STORY> D-<k>` or `none`: the earlier answered Decision whose question this one repeats, named after the history was searched.
- **Concerns** - the capabilities of the capabilities index the Decision concerns, one or more: the key the history is grouped by.

## Relations

- **part_of** → [Story](ontology-story-blueprint) - a Decision lives in the Decisions block of the story that asked it
- **answered_by** → [Competence Boundary](ontology-competence-boundary-blueprint) - the Human side: the LLM asks, the Human answers, software checks the record

## Constraints

- **Meaningful or not asked** - the consequences of the options must differ; an ask whose options all lead to the same place is not put to the Human.
- **The question carries no answer** - an option is never named so that it reads as the right one.
- **Picture first** - the Situation is drawn before the Options are written; options are drawn together with what follows from them.
- **Software checks the shape, never the judgement** - the check verifies that the question, at least two options, consequences per option and a dated answer are present, that `Changed` and `Supersedes` resolve, and flags options whose consequence text is identical. Whether the consequences differ materially stays with review and the Human.
- **Frozen once answered** - an answered Decision is not edited; a changed mind is a new Decision with `Supersedes`.
- **The precedent is the default** - a Decision already answered is the default the next time the same situation and the same options come up, also when they are worded differently. When its situation still holds, the LLM decides by it without an ask and says so in the story's Notes; when the situation changed, the new ask names it as its Precedent. Finding the same question is judgement; the [decision history](implementation-ahabase-decision-history) groups every Decision by the capabilities it concerns so the search reads one group.
- **Base and method** - the shape and its check are base. The craft stays method in the methods that inherit the base: drawing the minimal picture, criteria and scorecards for weighed choices, agreeing a picture across several seats.

## Example

[AHA-0038](AHA-0038) D-1, in short:

| Option | Enables | Excludes | Obliges |
|---|---|---|---|
| A - layer 1 as part of Story | a base home the package can check | aligning the method's duplicates in this story | three concepts, reworked standalone |
| B - a capability SubEpic | an isolated fast start | a defined Story | a second place that drifts toward overlap |
| C - nothing yet | the smallest step | any record of asks in the base | the record stays outside the base |

Question: where in the ahabase ontology does the structure of the decision ask live? Answer: A (Human, 2026-12-29).

## Related

- [ontology-story-blueprint](ontology-story-blueprint) - the story that holds the Decisions block
- [ontology-competence-boundary-blueprint](ontology-competence-boundary-blueprint) - why the Human is asked at all

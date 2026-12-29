# Competence Boundary Blueprint

> Who does what in the work on an Epic: the Human decides, software validates, the LLM executes knowledge.

**Ontology:** [00-ahabase-ontology-index](00-ahabase-ontology-index) → Knowledge structure → Competence Boundary
**Placement:** base - a declared division of responsibility whose software side is verifiable by definition
**State:** defined - the software side runs as `ahabase validate` and `ahabase verify`; the Human side is recorded as [Decisions](ontology-decision-blueprint) (AHA-0038)
**Story:** [AHA-0038](AHA-0038)

## Overview

**Competence Boundary** = the division of responsibility between the three parties that work on an Epic. Each side does what it is reliable at, and no side does another's work:

| Side | Competence | Reliable because |
|---|---|---|
| **Human** | decides: goals, priorities, the choices whose consequences differ | the Human carries the values and the accountability |
| **Software** | validates, verifies, computes: structure, references, naming, containment | deterministic - the same input gives the same answer |
| **LLM** | executes knowledge: writes stories, code and documents from the blueprints, judges semantics and quality | reads and writes language; non-deterministic, so its output is checked by software and decided by the Human |

## Attributes

- **Human side** - the choices only the Human makes. Its operational form is the [Decision](ontology-decision-blueprint): the moment the LLM must ask, and the record of the answer.
- **Software side** - what can be validated by software MUST be validated by software. A rule that software can check and does not is a gap, not a convention.
- **LLM side** - everything between: it proposes, writes and judges, and asks when the consequences of a choice differ.

## Relations

- **records** → [Decision](ontology-decision-blueprint) - the Human side's choices, asked by the LLM and checked by software
- **bounds** → [Story](ontology-story-blueprint) - the unit inside which the three sides meet

## Constraints

- **Software first** - a check that software can do is never left to the LLM or the Human.
- **The LLM asks, it does not decide** - a choice whose options lead to different consequences goes to the Human as a Decision; a choice whose consequences do not differ is the LLM's, said in the story's Notes.
- **The Human is asked with the consequences in view** - an ask without a picture, a clear question and per-option consequences is not a valid ask.

## Example

AHA-0038: the LLM measured that the base has no decision concept (LLM side), asked the Human where it lives (Human side, D-1) and lands a check of the record's shape (software side).

## Related

- [ontology-decision-blueprint](ontology-decision-blueprint) - the Human side's record
- [ontology-story-blueprint](ontology-story-blueprint) - where the three sides meet
- [00-ahabase-ontology-index](00-ahabase-ontology-index) - the boundary criterion: base is what software verifies

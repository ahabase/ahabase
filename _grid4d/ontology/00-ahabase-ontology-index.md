# ahabase Ontology

> The open foundation of ahabase: the concepts of a tool for building a knowledge base in which everyone shares their knowledge under control or protects it - the base that methods extend.

**Status:** accepted by the Human (2026-10-25, [AHA-0004](AHA-0004))

## Purpose

The premise (Human, 2026-10-25): the value of knowledge grows and must be protectable, while the cost of work - the creation of software included - falls. ahabase is therefore the tool to build a knowledge base where one's knowledge can be shared under control or protected. Its mechanism is open, because open code builds trust, adoption and contributions and a closed tool is cheap to rebuild anyway; what is protected is knowledge.

This ontology is the **base** of the architecture. A method is built on it and extends its concepts; the base never depends on a method. The same direction holds for code (a method imports the package) and for knowledge (a method's documents link to these, never the reverse).

| | ahabase - the base (open) | a method (protected) |
|---|---|---|
| What | the mechanism: structure that software can verify | the know-how: how to work well |
| Contents | primitives, the knowledge format, trust and boundaries, the safe, the doors and the plugin contract, the basis of collaboration | shaping, gradients, measurement, karma, tuned patterns and playbooks, the coordination of review seats |
| Zone | 0 Public | 3 Core and inward |
| Value | trust, adoption, a standard | the advantage of the method, its community and history |

## Taxonomy

The skeleton of the whole Epic. Layers 2 and 3 are defined now, because the next steps build them; layers 0 and 1 and the basis of collaboration are named here and defined when they are built (the move of the knowledge format is planned in the architecture blueprint).

| Layer | Concepts | State |
|---|---|---|
| 0 Primitives | Concept, Attribute, Relation, is_a, Ontology, Language | named - defined with layer 1 |
| 1 Knowledge structure (the grid4d format) | Epic, SubEpic, Repository, Instance, Knowledge, Knowledge Class, Scope (ontology, implementation, story), Document Pattern, Story, Decision, Competence Boundary, Requirement, Test, Issue, Idea, Artifact, Identity, Epic Inheritance, Plugged-in Epic, Knowledge Map (the record of what a story used; its evaluation is a method's), Artifact Map (the record of what a story changed), Lineage, Projection, Wiki Projection | named - defined when the format moves; Lineage and Projection defined first, because the transparency core verifies them (AHA-0009); Wiki Projection defined with its landing (AHA-0036); Story, Decision and Competence Boundary defined together, because the decision ask lives in the story and its check builds on both (AHA-0038); Knowledge Map defined with its writer (AHA-0047); Artifact Map defined with its writer (AHA-0048) |
| 2 Trust and boundaries | Trust Zone, Boundary (the safe's concepts - Safe Value through Scan Finding - are the ahabase-safe subepic's vocabulary, [00-ahabase-safe-ontology-index](00-ahabase-safe-ontology-index)) | defined - implementation state per concept (Agent Guard, Output Watch and Scan Finding planned) |
| 3 Platform | Door, Registry, Plugin, Health Check, Portability, Config | defined - implementation state per concept |
| Collaboration (basis) | Instance, Sharing, Review, Verdict | Review (with its Verdict) defined, the reading implemented (AHA-0044); Instance and Sharing named - defined with the collaboration stories |

## Vocabulary

### Knowledge structure

- [Grid4d](ontology-grid4d-blueprint) - the knowledge-tree format: folders, a self-registering identity, naming, structure, links - one home per rule
- [Lineage](ontology-lineage-blueprint) - the declared path from a concept to its code and back, and the check that both still agree
- [Projection](ontology-projection-blueprint) - a view generated from the documents, never written by hand, the same bytes every time
- [Wiki Projection](ontology-wiki-blueprint) - a projection into a GitHub-wiki mirror: generated, checked, published under the declared account (AHA-0036)
- [Story](ontology-story-blueprint) - the atomic increment of an Epic's change: requirements, tests, and the decisions asked of the Human
- [Knowledge Map](ontology-knowledge-map-blueprint) - a story's record of the knowledge it consumed, updated and created: recorded as the work happens, completed from git (AHA-0047)
- [Artifact Map](ontology-artifact-map-blueprint) - a story's record of the files it changed: its blast radius, derived from its own commits at completion (AHA-0048)
- [Decision](ontology-decision-blueprint) - one ask to the Human inside a task: a picture, one question, options with their consequences, the dated answer
- [Competence Boundary](ontology-competence-boundary-blueprint) - the Human decides, software validates, the LLM executes knowledge

### Trust and boundaries

- [Trust Zone](ontology-trust-zone-blueprint) - how far shared knowledge may travel, six zones by receiver distance
- [Boundary](ontology-boundary-blueprint) - the line between a person's personal side and what they share

The safe's concepts - Safe Value through Scan Finding - moved to the ahabase-safe subepic (2026-10-31, AHA-0018); their vocabulary and map live in [00-ahabase-safe-ontology-index](00-ahabase-safe-ontology-index).

### Platform

- [Door](ontology-door-blueprint) - a way in: the CLI, the MCP server, the Claude Code plugin
- [Registry](ontology-registry-blueprint) - the one list of commands, checks and tools behind every door
- [Plugin](ontology-plugin-blueprint) - a distribution that registers into the registry; a method is a plugin
- [Health Check](ontology-health-check-blueprint) - a named check that `doctor` runs
- [Portability](ontology-portability-blueprint) - one codebase on the OSes its users run: library, then dispatch, then own code; both variants in the same story
- [Config](ontology-config-blueprint) - where everything lives: the workspace, each epic's settings and data, the machine id - the first graduated capability (AHA-0021)

### Collaboration

- [Review](ontology-review-blueprint) - another seat judges a story at a named commit; its verdict answers one request and is read from the journal, never from prose

## Relations

- The [Lineage](ontology-lineage-blueprint) joins every concept of this ontology to the implementation blueprint and the code that implement it; a [Projection](ontology-projection-blueprint) such as the ontology map below shows the structure, generated from the documents.
- A [Boundary](ontology-boundary-blueprint) separates the personal side of a person from what they share; the [Trust Zone](ontology-trust-zone-blueprint) of shared knowledge says how far it travels.
- The safe's concepts serve this layer's structure: a [Safe Value](ontology-safe-value-blueprint) belongs to the innermost zone (its value lives in a [Store](ontology-store-blueprint), configuration holds a [Reference](ontology-reference-blueprint)), and the [Agent Guard](ontology-agent-guard-blueprint) keeps the [Boundary](ontology-boundary-blueprint) against agent reach - their vocabulary and relations live in [00-ahabase-safe-ontology-index](00-ahabase-safe-ontology-index).
- A [Door](ontology-door-blueprint) exposes the [Registry](ontology-registry-blueprint); a [Plugin](ontology-plugin-blueprint) registers commands and [Health Checks](ontology-health-check-blueprint) into it; a method is a plugin; every part of the base is [Portable](ontology-portability-blueprint) - one codebase on the OSes its users run.
- A method's concept extends a base concept: the base blueprint defines it, its basic attributes and relations; the method's blueprint keeps its own name, states which base concept it extends and adds its know-how (a story of the base has requirements and tests; a method's story adds gradients and karma).

## Constraints

- **The boundary criterion** (Human, 2026-10-25) - a concept belongs to the base when it describes structure and can be verified deterministically: what a thing is, what it looks like, how it is checked. It belongs to a method when it describes how to work well, so that publishing it would hand over the method's advantage. Applying the criterion is a reviewed judgment: every concept blueprint states its **Placement** with the reason, a test checks that the line exists, and review checks the reason.
- **Never back** (Human, 2026-10-25) - what enters the open zone stays open. The base takes in less, but for good: an open project that later closes what was open loses its community's trust.
- **Collaboration in three layers** (Human, 2026-10-25) - the basis of collaboration of individuals and small teams (instances, sharing by zone, review, boundaries) is open, because it drives adoption; the collaboration of organizations (central policies, corporate identity, audit, compliance) is a paid layer; tuned playbooks and the coordination of review seats are a method's know-how.
- **Direction** - a method's documents link to the base; the base names no document of a method. The base declares no parent: the relationship to the method that incubates its capabilities is recorded on the method's side only. The Epic header's remaining **Inherits** line is the last mark of the time when the story workflow lived in the method's tooling; it is removed together with the method's own reader of it (the steps are in the architecture blueprint).
- **Minimal** - every concept of the base is a public contract; it is defined when the next steps build on it, not in advance, and its **State** says whether it is implemented, implemented in part or planned.

## Ontology map

Generated by `ahabase ontology graph` - never edit by hand.

<!-- ontology-map:begin -->
```mermaid
flowchart LR
    subgraph F0[Knowledge structure]
        grid4d[grid4d]
        lineage[lineage]
        projection[projection]
        wiki[wiki]
        story[story]
        knowledge_map[knowledge map]
        artifact_map[artifact map]
        decision[decision]
        competence_boundary[competence boundary]
    end
    subgraph F1[Trust and boundaries]
        trust_zone[trust zone]
        boundary[boundary]
    end
    subgraph F2[Platform]
        door[door]
        registry[registry]
        plugin[plugin]
        health_check[health check]
        portability[portability]
        config[config]
    end
    subgraph F3[Collaboration]
        review[review]
    end
    subgraph F4[Capability subepics]
        ahabase_llm[ahabase-llm]
        ahabase_safe[ahabase-safe]
    end
    artifact_map -->|part_of| story
    artifact_map -->|complements| knowledge_map
    artifact_map -->|bounded_by| trust_zone
    boundary -->|uses| trust_zone
    competence_boundary -->|records| decision
    competence_boundary -->|bounds| story
    decision -->|part_of| story
    decision -->|answered_by| competence_boundary
    door -->|exposes| registry
    health_check -->|registered_in| registry
    knowledge_map -->|part_of| story
    knowledge_map -->|bounded_by| trust_zone
    knowledge_map -->|run_by| door
    lineage -->|run_by| door
    lineage -->|complements| projection
    plugin -->|registers_into| registry
    projection -->|run_by| door
    registry -->|read_by| door
    review -->|judges| story
    review -->|run_by| door
    review -->|bounded_by| competence_boundary
    story -->|part_of| grid4d
    story -->|contains| decision
    story -->|bounded_by| competence_boundary
    trust_zone -->|bounds| boundary
    wiki -->|extends| projection
    wiki -->|reads| grid4d
    wiki -->|exposed by| door
```
<!-- ontology-map:end -->

## Related

- [AHABASE](AHABASE) - the Epic
- [implementation-ahabase-architecture-blueprint](implementation-ahabase-architecture-blueprint) - base and method in code, the move and the turn of inheritance
- [implementation-ahabase-safe-blueprint](implementation-ahabase-safe-blueprint) - the safe, implementing layer 2
- [safe-first-public-capability](safe-first-public-capability) - why the safe comes first

# ahabase Artifact Map Blueprint

> How a story's artifact map is written: the story's own commits read from git, each file's lines summed, the Artifacts and Knowledge sections rendered, the map landed in the mark commit.

**Implements:** [ontology-artifact-map-blueprint](ontology-artifact-map-blueprint) - within [implementation-story-lifecycle-blueprint](implementation-story-lifecycle-blueprint)
**Story:** [AHA-0048](AHA-0048)
**Code:** artifact_map

## Overview

Capability map row 24. The map is carried from the practice that already writes one for every story: the same file name, the same title and notice, the same two sections split by extension, one row per file with its change. Its source is narrowed: the practice diffs two snapshots of the whole instance and then has to tell the story's lines apart from what parallel sessions and regenerations did in the same window - measured on this Epic's own maps, an untracked test cache entered the Artifacts of a story that never committed it. The base reads the story's own commits instead, so the map holds the story's blast radius by construction and needs no attribution section. The practice's sync-status section reads stores the base does not keep, so it is not carried.

## Rules

1. **The story's own commits** - The rows come from `git log` over the story tree's head, oldest first, one commit at a time: a commit counts when its subject names the story (`STORY(type): ...`, `type(STORY): ...`, `wiki: STORY ...`, `STORY type: ...` - the knowledge map's convention, one pattern function) and is not the completion's own mark commit (`STORY(chore): mark completed`). A merge lists no change (`--diff-merges=off`). Reason: a range diff against the main branch would carry unrelated mainline commits; a merge brings the other side's work; the mark commit is the completion's, and a re-run of the completion must not read its own previous output as story work.
2. **One row per file, lines summed** - A file's row carries the added and deleted lines summed over the story's commits (`--numstat`); a binary file carries `binary`. Renames are not detected (`--no-renames`): a rename is the deletion of the old path and the creation of the new. A path is judged by its last status over the story's commits: a file a story commit created and whose last change is a deletion leaves no row; a file it created, deleted and created again is at the tip and keeps its row with the lines summed over every commit; a file that existed before the story and that the story deleted keeps its row. Reason: the deletion of an existing file is blast radius, a scratch file that came and went is not, a file present at the completion is the story's work; rename detection is a similarity guess, and the map states facts.
3. **Names verbatim** - Both listings are read NUL-separated (`-z`), so a path git would quote (a space, a non-ASCII letter, a tab) lands as it is. A commit header is told apart by its shape - a numstat entry starts with a digit or `-`, and a name-status path is consumed by its position after the status, never tested as a header. A name that is not UTF-8 (only a Linux repository can hold one) lands with its bytes escaped (`\xff`), never as a crash after the knowledge map's rows. Reason: a quoted name would be a row that names no file.
4. **The text** - `# <STORY> Artifact Map`, the notice `> Auto-generated at story completion.`, then `## Artifacts` (every path not ending `.md`) and `## Knowledge` (every `.md`), rows sorted by path, a section with no row left out, `_The story's commits change no file._` when there is none. The story's own `<STORY>-artifact-map.md` is never a row. The file is written with `\n` line ends and only when its text differs. Reason: the same commits give the same bytes, so a re-run writes nothing and the map is never its own row.
5. **Written at completion, in the mark commit** - `complete` writes the map under the knowledge map's lock, after the knowledge map's rows and before the mark, so the map, the rows and the status land in one commit; a failure to read the commits refuses before the mark with the named re-run. The archive rehearsal does not write it: the map names paths in backticks, not links, so it adds no finding to judge. Reason: the completion is the one step every story passes, and its commits are final only there.

## Template

| Path | Purpose |
|------|---------|
| `src/ahabase/artifact_map.py` | `changes`, `render`, `write`, `mark_subject` |
| `src/ahabase/story.py` | `complete` writes the map in the mark commit |
| `tests/test_artifact_map.py` | the suite: the rows on a scratch Epic's story worktree, the net state, the quoted names, the completion, the mutants |

## Structure

```
# <STORY> Artifact Map

> Auto-generated at story completion.

## Artifacts

- `<path>` (+<added> -<deleted>)

## Knowledge

- `<path>.md` (+<added> -<deleted>)
```

## Example

The map this Epic's AHA-0047 would have received, rendered from its commits:

```
# AHA-0047 Artifact Map

> Auto-generated at story completion.

## Artifacts

- `src/ahabase/cli_story.py` (+25 -2)
- `src/ahabase/knowledge_map.py` (+406 -8)
...

## Knowledge

- `_grid4d/ontology/ontology-knowledge-map-blueprint.md` (+47 -0)
...
```

## Related

- [ontology-artifact-map-blueprint](ontology-artifact-map-blueprint) - the concept
- [implementation-knowledge-map-blueprint](implementation-knowledge-map-blueprint) - the story's other record, whose commit convention this map reads
- [implementation-story-lifecycle-blueprint](implementation-story-lifecycle-blueprint) - the completion that writes the map

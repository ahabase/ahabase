# ahabase Knowledge Map Blueprint

> How a story's knowledge map is written: one row function, the agent hook `ahabase story record`, and the Created and Updated rows the completion derives from the story's commits.

**Implements:** [ontology-knowledge-map-blueprint](ontology-knowledge-map-blueprint) - within [implementation-story-lifecycle-blueprint](implementation-story-lifecycle-blueprint)
**Story:** [AHA-0047](AHA-0047)
**Code:** knowledge_map

## Overview

Capability map row 5. The writer is carried from the practice that already keeps every story's map (the same row shape, the same action ranking, the same shell-read and git-derivation rules) and narrowed to the base's containment: a map records documents of its own repository only. Three writers share one function, `record`; the hook and the completion are its only callers, so the map keeps one format whatever wrote a row. The hook is a Claude Code `PostToolUse` command - the agent configures it, the base never writes an agent's settings.

## Rules

1. **One row function** - `record(map, name, action, kind)` writes `- [Name](Name) (Kind)` into the `## <Action>` section (created at the end of the map when absent) and returns whether the map changed. A row already held at the same or a stronger action is a duplicate; a weaker one moves (Consumed < Updated < Created). A row outside the action sections is a duplicate for a read and moves for a write. The pattern template's placeholder row (`- {DOC} ...`) leaves a section with its first real row; nothing else in the map changes. Reason: a read then an edit is an edit, and the first write is the ceiling - the ranking the practice measured (a name-only dedupe swallowed every edit after a read).
2. **The kind follows the name** - `Generated` for a page under `_generated/`, `Rule` for `-blueprint` and `-mapping`, `Check` for `-tests`, `Entry` otherwise. Reason: the kind is what the link check reads (`(Generated)` declares a target absent from a fresh clone).
3. **The story is the calling tree's** - The hook resolves the event's `cwd` to its git top level, loads the Epic there and reads the story from the branch `feature/<PREFIX>-<NNNN>[-<slug>]` (the def file's prefix); the map is that tree's `_grid4d/story/<STORY>-knowledge-map.md`, which must exist. A tree on no story branch records nothing; a story whose `**Status:**` is `completed` records nothing (its map is frozen). Reason: the lifecycle binds a story to its worktree and its branch and stores nothing beside the tree - the hook reads the same binding, so no pointer to an "active story" can drift.
4. **What is recordable** - A `.md` file under `_grid4d/` of the SAME repository as the story tree (its git common dir is the story tree's - a read in the main tree of a document the story tree also holds is the same repository), present in the story tree at the same path unless it is a generated page, and never the story's own document or a story map (`<STORY>-knowledge-map`, `<STORY>-artifact-map`). Each refusal is a line naming why. Reason: another repository's knowledge must never enter the map (the trust-zone rule - the practice found plugged-in Epics' documents in its maps and closed the path fail-closed); a row the story tree cannot resolve fails the link check at completion.
5. **The event's actions** - `Read` is Consumed, `Write` Created, `Edit` Updated, `Bash` Consumed for every existing knowledge document its command names; any other tool records nothing. A relative file path resolves against the event's `cwd`. In a shell command a `_grid4d/.../x.md` path counts absolute or relative, with either separator and a drive letter (`C:\...\_grid4d\...`), a bare `x.md` counts when it resolves into a `_grid4d` folder, a leading `cd DIR &&` moves the base, `$HOME` is the one variable resolved, and a revision spelling (`REV:path`, `git show HEAD:...`) never counts - it names no file the command read. Reason: most knowledge is read through the shell; counting absolute paths only left maps empty (measured by the practice).
6. **The door never fails the tool** - `ahabase story record` reads the event JSON on stdin and exits 0 whatever it is fed: one `record: ...` line per document on stderr - what was recorded, or why not - and `record: not recorded: <reason>` for an event it cannot place (not JSON, not an object, a `tool_name`, `cwd`, `file_path` or `command` that is not a string, a `tool_input` that is not an object, no story, a frozen map). Each refusal names the path with `/`, whatever the platform. Reason: a hook that fails breaks the agent's tool call; a silent hook hides why a row is missing.
7. **One writer at a time** - the hook writes under a lock file in the repository's common git directory, one per story (`ahabase-km-<STORY>.lock`, the platform arm's lock: released on process death, a bounded wait of 10 s, then a named refusal), and the completion writes under the same lock and marks the story completed only while it holds it - a refused lock leaves the tree as it was, so the named re-run reaches. Reason: parallel tool calls fire parallel hooks, and two read-modify-write cycles on one file lose a row.
8. **The completion derives Created and Updated from git** - Before any write, complete reads the story's commits one at a time in order (subjects `STORY(type): ...`, `type(STORY): ...`, `wiki: STORY ...`, `STORY type: ...`; the id ends at a word boundary; a merge adds nothing) and folds each document's net state: an add is Created, a change Updated, a delete removes it, a pure rename adds nothing, a rename out of an excluded zone (a part starting with `_`, `history/`) re-enters as Created and into one leaves the record. Under the map's lock it writes the missing rows through `record` for the documents the tree holds (one a later commit removed gets no row), then marks the story completed - both in the mark commit. Consumed is never derived. The archive rehearsal does not write these rows: every row names a document the tip holds, so it adds no finding to judge. Reason: git is the one record no tool bypasses - a story written with heredocs and scripts left a map that was not poor but false (measured by the practice: 43 documents created, the map said 1).

## Template

| Path | Purpose |
|------|---------|
| `src/ahabase/knowledge_map.py` | `record`, `role`, `hook`, `shell_paths`, `story_of`, `map_path`, `change_set`, `reconcile`, `map_lock` |
| `src/ahabase/cli_story.py` | the door: `ahabase story record` (the event on stdin) |
| `src/ahabase/story.py` | `complete` derives the change set before any write and reconciles the map in the mark commit |
| `tests/test_knowledge_map.py` | the suite: the writer, the hook on a scratch Epic's story worktree, each refusal, the door, the completion's rows, the mutants |

## Structure

The agent's project settings (`.claude/settings.json` of the consumer's repository, or the user's) carry the hook:

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Read|Write|Edit|Bash",
        "hooks": [{"type": "command", "command": "ahabase story record"}]
      }
    ]
  }
}
```

An installation whose agent already runs another knowledge-map writer on the same story trees configures one of them, not both.

## Example

```
$ echo '{"tool_name": "Read", "cwd": "'"$PWD"'", "tool_input": {"file_path": "_grid4d/ontology/ontology-story-blueprint.md"}}' | ahabase story record
record: recorded: ontology-story-blueprint (Rule) as Consumed in AHA-0047-knowledge-map.md
```

## Related

- [ontology-knowledge-map-blueprint](ontology-knowledge-map-blueprint) - the concept
- [implementation-story-lifecycle-blueprint](implementation-story-lifecycle-blueprint) - the completion that reconciles the map

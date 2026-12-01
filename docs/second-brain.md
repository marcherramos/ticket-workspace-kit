# The second brain

A shared folder, outside any workspace, where the knowledge that outlives a
ticket is kept: how systems really are, decisions and their reasons, runbooks
that worked, which internal portal grants what. People read it in an editor;
agents read it at the start of every session.

## The design goal: no prior knowledge required

An agent arriving for the first time must be able to answer two questions
without anyone explaining the folder:

1. *Where is what I need?*
2. *Where does what I just learned go?*

Three files and one script make that possible.

| File | Role |
|---|---|
| `AGENTS.md` | The contract: how to read, how to write, what never goes in. It describes the *rules*, not the current folders, so it does not go stale when sections are added |
| `index.md` (root) | Every section with one line saying what belongs in it |
| `<section>/index.md` | Every note of the section with its one-line summary |
| `log.md` | Append-only list of changes, newest last |
| `_tools/brain_lint.py` | Rebuilds the generated part of the indexes and fails on notes without front matter, missing indexes and broken links |

The structure is **not hard-coded**. The linter indexes whatever folders
exist, and the description of a section lives in that section's own
`index.md`. To add a kind of knowledge, create a folder with an `index.md`;
the root index picks it up on the next `--fix`.

### Why generated indexes

An index maintained by hand is correct on the day it is written. The summary
of each note lives in the note's front matter, and the index is derived from
it, so the two cannot disagree. The linter runs in seconds and can be a
pre-commit hook or a CI job on the brain's own repository.

### Why the agent reads so little of it

The session-start hook injects only the contract and the root index (capped at
60 lines each). Everything else is opened on demand by following links.
Loading a whole knowledge base at the start does not scale and crowds out the
task.

## The house tools directory

`company/tools.md` is a table: the need, the tool, where it is, how to request
it and the typical wait. It exists because the most common dead end in
platform work is not technical: it is not knowing which portal opens a
firewall rule or who approves an account. With the table in the brain, the
agent answers "request it in X with these fields" instead of "ask someone".

The copy in this repository is **fictional** (`example.com`).

## Adopting it on an existing folder

```bash
python bin/new-workspace.py PLAT-1 --brain /path/to/existing --init-brain
python /path/to/existing/_tools/brain_lint.py --fix
```

`--init-brain` only adds what is missing; it never overwrites. The first lint
run lists every note without front matter. Add `title`, `type`, `summary`,
`updated` and `status` to the notes that matter and mark the rest `stale`.

## What it is not

- Not a wiki replacement. Long-form documentation stays in Confluence; the
  brain links to it.
- Not a log store. Summarise and link.
- Not private. Assume everyone on the team, and every agent they run, reads it.

## Open questions

- Staleness is only reported by age. Verifying that a note is still true
  needs an owner or a check per note.
- Concurrent writers are handled by the storage (a synced folder or a Git
  repository), not by the kit.
- The linter does not scan for secrets.

# 0003 - The brain's indexes are generated, its structure is not fixed

Status: accepted · 2026-12-01

## Context

The second brain must be usable by an agent that has never seen it, and it
must stay that way as people add sections nobody planned.

## Decision

- A contract file (`AGENTS.md`) states the rules for reading and writing. It
  does not list the folders.
- Each note carries its own one-line summary in front matter.
- A script derives every index from the notes and the folders that exist, and
  fails when a note has no front matter or a link is broken.

## Alternatives considered

- **A fixed taxonomy** (for example PARA or numbered categories). Predictable,
  but it forces every team into the same shape, and the agent must be told
  the taxonomy.
- **Indexes maintained by the agent.** They drift: the index is right on the
  day it is written.
- **No indexes, search only.** Works for finding a known term; fails for
  "what do we know about this system?".

## Consequences

- The linter must be run after writing. It is cheap, and it can be a
  pre-commit hook on the brain.
- Summaries become the main quality lever: a vague summary makes a note
  invisible.

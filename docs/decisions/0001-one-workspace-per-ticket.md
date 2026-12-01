# 0001 - One workspace per ticket

Status: accepted · 2026-12-01

## Context

Platform engineers switch between tickets several times a day. An agent
session that carries the previous ticket's files, plans and assumptions makes
mistakes that are hard to notice.

## Decision

Every ticket gets its own folder, created by a script from a template. The
folder holds the ticket snapshot, the tasks, clones of the repositories in
scope and the agent configuration. Shared knowledge lives outside it, in the
second brain.

## Alternatives considered

- **One long-lived workspace with a folder per ticket.** Less setup, but the
  agent's instructions and context are shared across tickets.
- **Git worktrees of a single repository.** Good when a ticket touches one
  repository; platform tickets often touch several, plus documents.

## Consequences

- Setup must be one command and idempotent, or nobody will use it.
- Updating the kit does not update existing workspaces; re-running the
  installer adds missing files and `--force` overwrites.
- Knowledge must be moved to the brain when the ticket closes, or it is lost
  with the folder.

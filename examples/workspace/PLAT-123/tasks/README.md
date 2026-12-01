# Tasks

One file per task: `T01-short-slug.md`, `T02-…`. The session-start hook reads
the front matter, so keep the keys exactly as below.

```markdown
---
id: T01
title: Remote state bucket exists with versioning and encryption
status: todo
verified: no
---

## Goal

One observable outcome. If you cannot say what exists or changed when it is
finished, the task is not defined yet.

## Acceptance criteria

- [ ] `terraform validate` passes in `repos/infra/state`
- [ ] The plan shows versioning and SSE enabled on the bucket

## Evidence

Filled by the verifier: the command that was run and its output, per criterion.

## Notes
```

- `status`: `todo`, `doing`, `blocked` or `done`. A blocked task says what it
  waits for in Notes.
- `verified`: `yes` only after the `verifier` agent returned PASS for every
  criterion.
- A task that starts with "decide…" is not a task: it is a question for the
  user. Put it under "Open questions" in `ticket.md`.

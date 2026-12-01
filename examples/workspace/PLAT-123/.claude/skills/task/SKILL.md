---
name: task
description: Creates or updates a task file in tasks/ with an observable goal and acceptance criteria that can be checked by execution, and moves tasks between todo, doing, blocked and done. Use when the user approves a breakdown, says "add a task", "start T02", "mark T03 done" or "what is left", or when work appears that is not written down as a task.
---

# Define and track a task

Tasks live in `tasks/` as `T01-short-slug.md`. The format and the allowed
values are in `tasks/README.md`; follow it exactly, because the session-start
hook parses the front matter.

## Creating a task

A task is not defined until it has all three:

| Field | Bad | Good |
|---|---|---|
| **Observable goal** (the title) | "Improve the pipeline" | "The deploy job fails when `terraform plan` reports drift" |
| **Acceptance criteria** | "It works" | "`actionlint` passes; a run on a branch with drift exits non-zero" |
| **How it is verified** | "Reviewed the diff" | the command, test or query that proves each criterion |

If one is missing, ask. Do not fill it in to avoid the question.

Number tasks in order (`T01`, `T02`…) and never reuse an id.

## Moving a task

- `todo` → `doing`: only one task in `doing` at a time. Finish or block the
  current one first.
- `doing` → `blocked`: write in Notes what it waits for and who can unblock it.
- `doing` → `done`: **only after verification.** Delegate to the `verifier`
  agent with the task file path. Paste its verdict under Evidence. Set
  `verified: yes` only if every criterion is PASS.
- If the verifier returns FAIL, the task stays in `doing`. Fix, then verify
  again. After three failed rounds, stop and tell the user what is failing.

Tick an acceptance criterion (`- [x]`) only when its evidence is written.

## Listing

When asked what is left, read the front matter of every file in `tasks/` and
answer with a short table: id, title, status, verified.

## Common mistakes

- Marking `done` because the code looks right. Reading is not verifying.
- Editing a criterion after the work so that it matches what was built. If the
  criterion was wrong, say so and ask.
- Slicing into eight five-minute tasks. Every hand-off costs context.

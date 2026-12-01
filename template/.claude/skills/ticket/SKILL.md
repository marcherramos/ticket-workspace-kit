---
name: ticket
description: Reads the ticket this workspace belongs to (Jira through the Atlassian MCP, or ticket.source.json when offline), snapshots it into ticket.md, looks up prior knowledge in the second brain and proposes a task breakdown with acceptance criteria. Use at the start of a workspace, or when the user says "read the ticket", "what does the ticket ask", "break this down" or "refresh the ticket".
---

# Read the ticket and propose the breakdown

The output of this skill is **a snapshot and a proposal, not executed work**.
Stop after presenting the proposal: the user approves the tasks.

## Step 1 — Get the ticket

Read `.workspace.json` for the ticket key and `ticket_source`.

- `jira-mcp`: fetch the issue with the Atlassian MCP tools (summary,
  description, acceptance criteria, status, assignee, linked issues, the last
  comments). If the MCP is not authenticated, say so and ask the user to run
  `/mcp`; do not guess the content.
- `file`: read `ticket.source.json`.

Fetch linked Confluence pages only when the ticket points to them and they are
needed to understand the request.

## Step 2 — Write `ticket.md`

```markdown
# <KEY> — <summary>

Source: <Jira URL or ticket.source.json> · Snapshot: <YYYY-MM-DD>

## What is asked
<the request in your own words, three to six lines>

## Acceptance criteria (from the ticket)
- <verbatim or closely paraphrased; say "none stated" if there are none>

## Context found
- <links, linked issues, facts from the brain, with where each came from>

## Open questions
- <what the ticket does not say and the work depends on>

## Out of scope
- <things that look related but the ticket does not ask for>
```

Rules:

- **Separate what the ticket says from what you infer.** An inference goes
  under Open questions until the user confirms it.
- If the ticket has no acceptance criteria, do not invent them silently:
  propose them and mark them as proposed.

## Step 3 — Check the brain before planning

If a brain is linked, read its `AGENTS.md` and `index.md`, then follow the
indexes to anything about the systems, repositories or runbooks the ticket
names. Look in `tickets/` for earlier tickets on the same system. Check
`company/tools.md` when the ticket needs access, an environment or an
approval. Cite every note you used under "Context found".

Do not read the whole brain. Follow links.

## Step 4 — Propose the tasks

Break the work down until each task:

1. has **one observable outcome** as its title,
2. has **acceptance criteria that can be checked by running something**
   (a command, a plan, a test, a query), and
3. fits in one working session.

Three to seven tasks is normal. More usually means over-slicing; fewer than
two on a large ticket usually means the criteria are vague.

Order them, note real dependencies, and put first any task that removes an
unknown (a measurement, a spike, a question to another team).

Do not add a task whose goal is "verify" or "test everything". Verification
is the last step of every task (the `verifier` agent), not a task of its own.

Anything that starts with "decide" is not a task. It is an open question for
the user and it blocks the tasks that depend on it.

## Step 5 — Present and stop

Show: the summary of `ticket.md`, the open questions, and the proposed tasks
as a table (id, title, criteria, depends on). Ask for approval.

Only after the user approves, create the task files with `/task`.

## Common mistakes

- Planning from the ticket title without reading the description and comments.
- Turning an assumption into an acceptance criterion.
- Creating task files before the user has seen the breakdown.
- Skipping the brain and rediscovering something a previous ticket documented.

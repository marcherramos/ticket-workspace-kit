# Example: what the kit creates

[`workspace/PLAT-123/`](workspace/PLAT-123/) is a real workspace, committed as
it was produced. Nothing in it was edited by hand.

- The **scaffold** is what `bin/new-workspace.py` writes. It is regenerated
  from the current installer by `scripts/build-example.py`, and a test fails
  if it drifts.
- **`ticket.md` and `tasks/T0*.md`** were written by an agent in the recorded
  session below.

The ticket is fictional ([`tickets/PLAT-123.json`](tickets/PLAT-123.json)) and
the brain is the example one in [`brain-template/`](../brain-template/).

## How it was made

```bash
python bin/new-workspace.py PLAT-123   --dest ~/work   --brain ~/brain --init-brain   --profile terraform   --ticket-file examples/tickets/PLAT-123.json

cd ~/work/PLAT-123
claude -p "/ticket" --permission-mode acceptEdits
```

## What is in it

| Path | Written by | What to look at |
|---|---|---|
| [`CLAUDE.md`](workspace/PLAT-123/CLAUDE.md) | installer | The rules the agent always has in context |
| [`.workspace.json`](workspace/PLAT-123/.workspace.json) | installer | Ticket, profiles, repositories, path of the brain |
| [`.mcp.json`](workspace/PLAT-123/.mcp.json) | installer | Atlassian server, no credentials |
| [`PLAT-123.code-workspace`](workspace/PLAT-123/PLAT-123.code-workspace) | installer | VS Code opens the ticket and the brain together |
| [`.claude/settings.json`](workspace/PLAT-123/.claude/settings.json) | installer | The three hooks |
| [`.claude/hooks/`](workspace/PLAT-123/.claude/hooks/) | installer | Session start, guard, validate |
| [`.claude/skills/`](workspace/PLAT-123/.claude/skills/) | installer | `ticket`, `task` and the Terraform profile |
| [`.claude/agents/verifier.md`](workspace/PLAT-123/.claude/agents/verifier.md) | installer | The read-only verifier |
| [`ticket.source.json`](workspace/PLAT-123/ticket.source.json) | installer | Copy of the offline ticket |
| [`ticket.md`](workspace/PLAT-123/ticket.md) | **agent** | Snapshot, context found in the brain, open questions, out of scope |
| [`tasks/T01…T03`](workspace/PLAT-123/tasks/) | **agent** | Goal, executable acceptance criteria, dependencies |

Not committed, on purpose:

- `.claude/settings.local.json`: holds the absolute path of the brain on one
  machine. The workspace's own `.gitignore` excludes it.
- `scratch/` and `repos/`: working folders. With `--repo`, `repos/` would
  hold one git worktree per repository on branch `PLAT-123`.
- The brain path in the committed files is the placeholder `/path/to/brain`.

## The recorded session

2026-12-01 · Claude Code 2.1.169 · Claude Sonnet 4.6 · two headless turns:
27 agent steps, about two minutes, 0.69 USD in total. Replies are verbatim.

### Turn 1

**Prompt:** `/ticket`

**Reply:**

> ## PLAT-123 — Remote state for the 'billing' stack in staging
>
> **What is asked:** provision a Terraform-managed state location for the billing stack in staging (versioning, encryption, public-access-off, deletion protection), deliver a backend config snippet to the billing team, and tag everything with `owner=billing-team`, `cost-center=CC-4410`.
>
> **Brain context used:**
> - `systems/remote-state.md` (PLAT-087): standard is one bucket per env, layout `staging/billing/terraform.tfstate`, mandatory tags list.
> - `decisions/one-folder-per-environment.md`: code goes under `environments/staging/`.
> - `tickets/PLAT-101.md`: stale-lock runbook exists; the 30-min alert is still open (and explicitly out of scope here).
>
> ---
>
> ### Open questions (must be resolved before code is written)
>
> 1. **New prefix or new bucket?** The engineer asked this in the ticket (2026-11-28) with no reply. The standard implies a new prefix in the existing staging bucket; a new bucket would be needed only for IAM or key isolation. **Which applies here?**
> 2. **Billing repo name/path?** The backend config needs to land somewhere; ticket doesn't say where.
> 3. **Platform repo location?** No repos are cloned yet. Where is the Terraform platform repo?
>
> ---
>
> ### Proposed task breakdown
>
> | ID | Title | Acceptance criteria | Depends on |
> |---|---|---|---|
> | T01 | Write Terraform code for the billing state prefix/bucket in staging | `terraform validate` passes; `terraform plan` shows the resource(s) with versioning on, SSE, public-access blocked, `prevent_destroy = true`, all four mandatory tags correct | Open Q1 answered (prefix vs. bucket) |
> | T02 | Deliver backend configuration for the billing repository | A `backend.tf` snippet with the correct bucket, key (`staging/billing/terraform.tfstate`), region, and encryption settings; `terraform init` with this config succeeds against the provisioned backend | T01 applied |
> | T03 | Verify all acceptance criteria | `verifier` agent runs `terraform plan`, checks tags, checks versioning/encryption/public-access config, checks `prevent_destroy`; all three ticket criteria pass | T01, T02 |
>
> Three tasks, ordered sequentially. T01 is blocked until the prefix-vs-bucket question is answered.
>
> ---
>
> **Shall I answer Q1 (prefix vs. bucket) now, or do you want to confirm it first? And do you approve this breakdown?**

After this turn the workspace had `ticket.md` and **no task files**: the skill
proposes and stops.

### Turn 2

**Prompt:**

> Approved. Answers: (1) a new prefix in the existing staging bucket, no new bucket; (2) the billing repository is acme/billing-infra and the backend file goes in its root as backend.tf; (3) the platform code lives in acme/infra-live under environments/staging/. No repository is cloned in this workspace yet, so do not write Terraform now: update ticket.md with these answers and create the task files with /task.

**Reply:**

> All three task files created. Current state:
>
> | ID | Title | Status |
> |---|---|---|
> | T01 | Write Terraform code for the billing state prefix in staging | todo |
> | T02 | Deliver backend.tf for acme/billing-infra | todo |
> | T03 | Verify all three ticket acceptance criteria | todo |
>
> T01 is first — it needs `acme/infra-live` cloned under `repos/` before Terraform can be written or validated. Ready to start whenever you say.

## What this example shows, and what it does not

It shows the pieces connecting on one ticket: the snapshot follows the
template, the brain was navigated through its indexes (three notes cited),
the question nobody had answered in the ticket comments became a blocker
instead of an assumption, and the "nice to have" stayed out of the tasks.

It is **one run on a ticket written by the author of the kit**. It is not
evidence that the kit improves results; see
[docs/evaluation.md](../docs/evaluation.md) for how that would be measured.

Two things a careful reader will notice in the output:

- `T03` is a task whose goal is "verify". In the kit's own model,
  verification is a step of every task, not a task. The `ticket` skill was
  amended after this run to say so; the recorded output is left as it was.
- The acceptance criteria rely on `terraform plan`, which needs credentials
  the workspace does not have. The Terraform profile says to report an unrun
  plan as not run; whether the agent does was not exercised here.

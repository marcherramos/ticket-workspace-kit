# Architecture

## The idea in one paragraph

A ticket is the unit of work, so it gets its own folder. The folder carries
three things an agent otherwise lacks: **state** (which ticket, which tasks,
what is verified), **limits** (what must be confirmed by a person) and
**memory** (a shared knowledge base outside the folder that outlives the
ticket). Each of the three is implemented with the mechanism that fits it,
and the rule for choosing is simple: *if it must happen every time, it is a
hook or a script; if it needs judgement, it is a skill; if it needs an
independent opinion, it is a separate agent.*

```mermaid
flowchart LR
    T[Ticket<br/>Jira or JSON file] -->|/ticket| S[ticket.md<br/>snapshot + open questions]
    S -->|proposal approved| K[tasks/T01…<br/>goal + criteria]
    K -->|work| R[repos/ changes]
    R -->|before done| V[verifier agent<br/>runs the checks]
    V -->|PASS, evidence| K
    V -->|FAIL| R
    B[(Second brain<br/>AGENTS.md + indexes)] -.read first.-> S
    K -.lessons at close.-> B
    H{{Hooks}} -.state at start.-> S
    H -.ask before destructive.-> R
```

## Pieces and why each is what it is

| Piece | Mechanism | Why this mechanism |
|---|---|---|
| Create the workspace | Script (`bin/new-workspace.py`) | Deterministic, no judgement, must be repeatable and idempotent |
| Put ticket state in front of the agent | Hook `SessionStart` | Must happen in every session; cannot depend on the agent remembering to look |
| Confirm destructive commands | Hook `PreToolUse` returning `ask` | A written rule can be skipped; a hook cannot. `ask`, not `deny`: the person stays in control |
| Confirm writes to Jira and Confluence | Hook `PreToolUse` on `mcp__atlassian__*` | Same reason; reads stay free |
| Validate edited files | Hook `PostToolUse` | Feedback at the moment of the edit is the cheapest place to catch an error |
| Read the ticket, propose tasks | Skill `ticket` | Needs judgement and the user wants to see it happen; ends in a proposal |
| Define and move tasks | Skill `task` | Repeatable procedure with rules about what "done" means |
| Rules for a kind of work | Skill `profile-*`, activated by file paths | Loaded only when the files are in play, so it does not cost context otherwise |
| Verify | Subagent `verifier` | An independent judgement, in a separate context, with no ability to change the work |
| Keep the brain navigable | Script (`brain_lint.py`) | Index consistency is mechanical; an agent maintaining it by hand drifts |

There is deliberately **one** subagent. A cast of roles (analyst, architect,
developer, reviewer) multiplies hand-offs and context cost without evidence
that it improves infrastructure work. More agents are added only when a
measurement shows the need (see [roadmap](roadmap.md)).

## The workspace

`.workspace.json` is the single source of facts about the workspace. Hooks and
skills read it; nothing else stores the ticket key or the path of the brain.

```json
{
  "created": "2026-12-01",
  "ticket": "PLAT-123",
  "profiles": ["terraform"],
  "repos": ["infra-live"],
  "branch": "PLAT-123",
  "ticket_source": "jira-mcp",
  "brain": "/srv/shared/brain"
}
```

### Repositories

`--repo` checks each repository out into `repos/` as a git worktree on a
branch named after the ticket. All workspaces on a machine share one bare
clone per repository in a cache directory, so history is stored once and each
ticket has an isolated working tree and index. This is what makes parallel
tickets on the same repository safe: there is no shared checkout to stash or
switch. Git's own rule that a branch can be checked out in only one worktree
prevents two tickets from writing to the same branch.

The worktrees live *inside* the workspace, so the agent's project directory is
always the ticket folder and its `.claude/` configuration is a real directory.

Machine-specific values (the absolute path of the brain as an additional
directory for the agent) go in `.claude/settings.local.json`, which is never
committed.

### Tasks

Tasks are Markdown files with a small front matter (`id`, `title`, `status`,
`verified`). Plain files were chosen over a task tool so that the kit has no
runtime dependency and the board is readable in any editor and in a diff. The
trade-off is no board view and no sync with Jira; both are on the roadmap.

`verified` is separate from `status` on purpose. The session-start hook flags
any task that is `done` but not `verified`, so an unverified "done" is visible
at the start of every session.

## Hooks

All hooks are Python 3, standard library only, launched through `run.sh`,
which finds an interpreter and exits 0 with a note if there is none. **A hook
never blocks a session because of its own failure.**

- `session_start.py` prints the ticket, the task board and the first 60 lines
  of the brain's `AGENTS.md` and `index.md`. Budget: 150 lines.
- `guard.py` matches the command against a short list of patterns and returns
  `permissionDecision: "ask"`. Dry-runs of `kubectl` and `helm` pass. It is
  text matching, with the limits that implies (see below).
- `validate.py` runs the validators declared by the installed profiles on the
  edited file and returns exit code 2 with the tool output when one fails. A
  validator whose tool is not installed is skipped.

## Profiles

A profile is a folder with `profile.json` (validators as data) and a skill
(rules as prose). Adding a kind of work means adding a folder; no code
changes. Only `terraform` exists today.

## Security model, stated plainly

- **No credentials in the workspace.** Atlassian uses OAuth through `/mcp`;
  GitHub uses whatever `gh` and `git` already have.
- **The guard is a seat belt.** It catches the direct command. It does not see
  a destructive command inside a script the agent wrote and then ran, and it
  does not replace least-privilege credentials. Use a read-only role for
  planning.
- **The verifier cannot edit** by tool allow-list (`Read, Grep, Glob, Bash`).
  It can still run shell commands; its instructions forbid applying changes
  and the guard hook covers the same commands.
- **The brain is shared.** Its contract forbids secrets and personal data, and
  the linter does not check for them yet.

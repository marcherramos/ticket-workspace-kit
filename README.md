# ticket-workspace-kit

[![ci](https://github.com/marcherramos/ticket-workspace-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/marcherramos/ticket-workspace-kit/actions/workflows/ci.yml)

A scaffold for platform and DevOps engineers who work Jira tickets on real
infrastructure with [Claude Code](https://code.claude.com/docs). One command
gives each ticket its own folder, where the agent already knows the ticket
and the team's notes, has to ask before `terraform apply`, and is told not to
call a task done until a second agent with no write tools has run the checks.

Status: proof of concept (v0.1). The mechanics are tested (52 tests, runnable
in a minute). Whether the agent does better work with it has not been
measured yet ([details](#what-works-today)).

## What changes

An agent is good at the task in front of it and bad at everything around it:
what the ticket really asked, what the team already knows, which command is
safe to run, and whether "done" was ever checked. In platform work that
surrounding context is most of the job. The kit puts it in files, and enforces
the parts that matter with scripts instead of instructions the agent may
forget.

| Working with an agent today | With the kit |
|---|---|
| You paste the ticket into the chat and explain the context again | `/ticket` reads the ticket, looks up what the team already wrote about those systems, and proposes tasks with criteria that can be checked by running something. It waits for your approval |
| `terraform apply` runs if the agent decides to | A hook turns it, and other destructive commands, into a confirmation prompt |
| "Done" means the agent said so | A separate verifier with no write tools runs each check and reports per criterion |
| What the team knows lives in heads and old tickets | The agent reads a shared notes folder before proposing tasks. Filing what it learned when the ticket closes is planned, not built |
| Two tickets fight over one checkout and one Python environment | Each ticket has its own branch, working tree and `.venv` |
| The agent assumes a linter ran | It is told at the start which tools this machine has, and to say when a check could not run |

## See it, without installing anything

An excerpt of what `/ticket` answered on a fictional ticket ("remote state for
the billing stack"). The text is the agent's, unedited; the full reply and
session are in [examples/](examples/README.md#the-recorded-session).

What to look for: the agent found a question nobody had answered in the
ticket's comments and made it a blocker, took the tagging standard from the
team's notes, and wrote criteria that can be checked by running a command.

> **Open questions (must be resolved before code is written)**
>
> 1. **New prefix or new bucket?** The engineer asked this in the ticket (2026-11-28) with no reply. The standard implies a new prefix in the existing staging bucket; a new bucket would be needed only for IAM or key isolation. **Which applies here?**
>
> | ID | Title | Acceptance criteria | Depends on |
> |---|---|---|---|
> | T01 | Write Terraform code for the billing state prefix/bucket in staging | `terraform validate` passes; `terraform plan` shows the resource(s) with versioning on, SSE, public-access blocked, `prevent_destroy = true`, all four mandatory tags correct | Open Q1 answered (prefix vs. bucket) |
> | T02 | Deliver backend configuration for the billing repository | A `backend.tf` snippet with the correct bucket, key (`staging/billing/terraform.tfstate`), region, and encryption settings; `terraform init` with this config succeeds against the provisioned backend | T01 applied |

It created no task file until the breakdown was approved. The example's own
notes also list what it got wrong.

The first lines the agent is given when a session starts in that workspace,
on a machine without Terraform:

```text
# Workspace for ticket PLAT-123
Profiles: terraform | Repos: none
Python environment: .venv (ready). Install and run Python only through it.
Container runtime: docker
Profile tools installed: none
Profile tools NOT installed: terraform, tflint, trivy. Checks that need them cannot run: say so, do not guess.

The ticket has not been read yet. Run /ticket (source: ticket.source.json).
```

And what the guard hook answers when the agent tries
`terraform apply -auto-approve`:

```json
{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason": "ticket-workspace-kit: this command changes real infrastructure or its state. Confirm before it runs."}}
```

## Terms used here

- **Hook**: a script Claude Code runs at a fixed moment (session start, before
  or after a tool call). It can add context, ask for confirmation or report a
  problem.
- **Skill**: a reusable instruction file the agent loads on demand, invoked as
  a slash command such as `/ticket`.
- **Verifier**: a second agent, in its own context, with no edit or write
  tools.
- **Brain**: a shared folder of Markdown notes (how systems are, decisions,
  runbooks, standards) that lives outside any ticket.
- **Profile**: the rules and the linter for one kind of work (Terraform,
  Ansible…).
- **MCP**: the protocol Claude Code uses to talk to external tools; here, to
  Jira and Confluence.
- **Worktree**: a second checkout of the same Git repository on another
  branch, sharing one copy of the history.
- **Scorecard**: a script with 13 pass/fail checks on the kit itself (the
  installer is complete and repeatable, no credentials in generated files).
  It says nothing about the agent's work.

## Quick start

Requirements: Python 3.11+, Git and Claude Code. Everything else is optional.

The commands are for bash (on Windows, Git Bash). In PowerShell, put each
command on one line without the trailing `\`.

```bash
git clone https://github.com/marcherramos/ticket-workspace-kit
cd ticket-workspace-kit

# Offline demo: a fictional ticket and a fresh example brain. No Jira needed.
python bin/new-workspace.py PLAT-123 \
  --dest ~/work \
  --brain ~/brain --init-brain \
  --profile terraform \
  --ticket-file examples/tickets/PLAT-123.json
```

Expected output:

```text
[new-workspace] new brain: copying the example brain into <home>/brain
[new-workspace] creating Python environment .venv
[new-workspace] created <home>/work/PLAT-123
[new-workspace] python: .venv | containers: docker
[new-workspace] profiles: terraform | brain: <home>/brain | repos: none
[new-workspace] next: open PLAT-123.code-workspace, start Claude Code and run /ticket
```

Run it again and it reports `updated`, and changes nothing.

Then open `~/work/PLAT-123/PLAT-123.code-workspace` in VS Code, start Claude
Code in it and run `/ticket`. It writes `ticket.md` and proposes tasks;
nothing else is created until you approve. After that, `/task` creates the
task files, the agent works through them, and each one goes to the verifier
before it is marked done.

With a real Jira Cloud ticket, drop `--ticket-file` and run `/mcp` once inside
Claude Code to sign in to Atlassian (OAuth; no token is stored in the
workspace). Add `--repo owner/name` for each repository the ticket touches.

## What works today

To check it yourself (about a minute, no network, no model calls):

```bash
python -m unittest discover -s tests     # 52 tests
python scripts/scorecard.py              # 13 mechanical checks
```

| Piece | State | How it is checked |
|---|---|---|
| `new-workspace.py`: scaffold, profiles, brain link, idempotent re-run | working | unit tests, scorecard A1-A2 |
| One worktree and branch per ticket from a shared cache; parallel tickets on the same repository | working | 7 unit tests against a local remote, plus one manual run with `gh` against a private GitHub repository |
| Python `.venv` per workspace, wired into VS Code | working | unit test that runs the environment's own `python` and `pip` |
| Session-start hook: ticket, task list, installed and missing tools, where to start in the notes folder | working | unit tests, scorecard A4, A7 |
| Guard hook: asks before destructive commands | working | unit tests on 48 commands, scorecard A7 |
| Guard hook: asks before any Atlassian tool that is not a read | working against the **documented** tool names | unit tests on 18 tool names taken from Atlassian's documentation; not checked against a live server |
| Validate hook: runs the profile's validator on edited files, by name or by path | working | unit tests with a stub validator |
| Six profiles: installation, validators and tool lists | working as data | unit test; **the validators themselves were not run** (only `docker` of their tools is installed on the development machine) |
| Brain contract, generated indexes, `brain_lint.py`, adopting an existing folder | working | unit tests, scorecard A11 |
| Hooks inside a real Claude Code session | working | one headless session: start context injected, `terraform apply` intercepted |
| Skills `ticket` and `task`, `verifier` agent, end to end | **two recorded sessions, not a measurement** | the one in [examples/](examples/README.md) stops at the task files; a second one, on another ticket, went through to committed, tested code. Both, with their defects, are in [evaluation](docs/evaluation.md#end-to-end-run) |
| The six profile skills | written, **behaviour not measured** | front matter only (scorecard A5); `scripting` was in use during the end-to-end run |
| Atlassian MCP against a live Jira | **not tested here** | endpoint responds; OAuth flow needs a Jira Cloud site |
| Skills `repo` and `close-ticket`, an observability profile | not built | see [roadmap](docs/roadmap.md) |

**What is not known.** Whether an agent does better work with the kit than
in a bare folder. Answering that needs the same tasks run with and without
it, several times, with a verifier the agent cannot see. The protocol is
written in [docs/evaluation.md](docs/evaluation.md) and has not been run.
The scorecard only answers "is the kit well formed?".

## Limitations

- Built for Claude Code. The brain's contract is tool-neutral (`AGENTS.md`);
  the hooks, skills and agent are not.
- The official Atlassian MCP server covers Jira and Confluence **Cloud** only.
- The guard hook matches command text, one simple command at a time. It is a
  seat belt, not a sandbox:
  - It does not see a destructive command inside a script file, an alias or a
    Makefile target.
  - Its list is short on purpose. It does not cover every cloud CLI
    (`gcloud`, `az`), database clients, or `rm` on local files.
  - It errs towards asking: `echo terraform apply`, a `grep` for
    `kubectl delete` or a commit message that quotes one will ask too.
  - It does not replace least-privilege credentials. Plan with a read-only
    role.
- Deleting a workspace folder leaves its branch in the shared cache; the next
  run prunes the stale worktree entry, and unpushed commits stay reachable on
  that branch.
- Tasks are plain files. There is no board and no sync back to Jira yet.
- Developed and tested on Windows (Git Bash) and Linux CI. macOS is untested.

## Using it

### What a workspace contains

```text
PLAT-123/
├── CLAUDE.md                  rules of the workspace (about 70 lines, always loaded)
├── PLAT-123.code-workspace    VS Code workspace: the ticket folder and the brain
├── .workspace.json            ticket, profiles, repos, path of the brain
├── .mcp.json                  Atlassian remote MCP server, no credentials
├── ticket.source.json         the offline ticket, when --ticket-file is used
├── ticket.md                  snapshot written by /ticket
├── tasks/                     one file per task: goal, criteria, evidence
├── repos/                     the repositories in scope, on the ticket's branch
├── scratch/                   throwaway files
├── .venv/                     Python environment of this ticket
├── .gitignore
└── .claude/
    ├── settings.json          the three hooks
    ├── settings.local.json    this machine's path to the brain (not committed)
    ├── skills/ticket          read the ticket, propose the breakdown
    ├── skills/task            create and move tasks
    ├── skills/profile-*       rules for the kind of work (Terraform, Ansible…)
    ├── profiles/*.json        validators and tools of each installed profile
    ├── agents/verifier.md     verification by execution, no write tools
    └── hooks/                 session start, guard, validate
```

### Profiles

Pass `--profile` once per kind of work the ticket involves:

```bash
python bin/new-workspace.py PLAT-123 --profile terraform --profile containers
```

| Profile | Rules for | Validator run on edit | Other tools it uses |
|---|---|---|---|
| `terraform` | Terraform and OpenTofu | `terraform fmt -check` | `tflint`, `trivy` |
| `containers` | Images and local stacks with Docker or Podman | `hadolint` | `docker` or `podman`, `trivy` |
| `ansible` | Playbooks, roles and inventories | `ansible-lint`, `yamllint` | `ansible-playbook` |
| `kubernetes` | Manifests, Helm charts, Kustomize | `kubeconform`, `helm lint` | `kubectl`, `kustomize` |
| `cicd` | Pipelines, with GitHub Actions as the worked case | `actionlint` | `gh`, `shellcheck` |
| `scripting` | Operational scripts in Python and shell | `shellcheck`, `ruff` | the workspace's `.venv` |

A profile is a folder with a `profile.json` (validators and tools, as data)
and a skill (rules, as prose). Adding one needs no code. Nothing breaks when a
tool is missing: its check is skipped and the agent is told it could not run.
The container runtime is detected when the workspace is created.

### Several tickets at the same time

Each workspace gets its own checkout of every repository, on a branch named
after the ticket, so two tickets can change the same repository at once
without stashing or switching branches:

```bash
python bin/new-workspace.py PLAT-123 --dest ~/work --repo acme/infra-live
python bin/new-workspace.py PLAT-456 --dest ~/work --repo acme/infra-live
# ~/work/PLAT-123/repos/infra-live  -> branch PLAT-123
# ~/work/PLAT-456/repos/infra-live  -> branch PLAT-456
```

The checkouts are [git worktrees](https://git-scm.com/docs/git-worktree) of
one clone kept in a shared cache (`~/.cache/ticket-workspace-kit/repos`, or
`--cache`), so a new ticket does not download or store the history again. The branch starts from the freshly fetched default
branch; if the branch already exists on the remote, it is continued. Git
refuses to open the same branch in two workspaces, which is the behaviour you
want. Use `--branch` for a different name and `--clone` for a plain full
clone instead of a worktree. Cloning by `owner/name` needs the
[`gh` CLI](https://cli.github.com/); a URL or a path does not.

### The Python environment

Every workspace gets a `.venv` (skip it with `--no-venv`). VS Code uses it as
the interpreter, and the workspace rules tell the agent to install and run
Python only through it and to record dependencies in `requirements.txt`.

### The shared notes folder ("brain")

A folder with a contract file (`AGENTS.md`), an index per section generated
from the notes themselves, and a linter that keeps them consistent, so an
agent that has never seen the folder can find old knowledge and file new
knowledge in the right place. It also holds the house standards: which
linters are mandatory per technology and where their shared configuration
lives. `--init-brain` creates one from the example; `--adopt-brain` adds only
the contract and the linter to a folder you already have. See
[docs/second-brain.md](docs/second-brain.md).

### The scorecard

Thirteen deterministic checks, each pass or fail, weighted by how serious a
failure would be:

- the installer produces a complete workspace and changes nothing on a second
  run;
- everything the instructions name exists;
- the text the agent always carries stays under a line budget;
- the hooks decide correctly on a fixed set of commands;
- there are no credentials in the generated configuration and no private data
  in the repository.

It runs in CI on pushes to `main` and on pull requests, where any score below
100 fails the build. The checks are listed in
[docs/evaluation.md](docs/evaluation.md).

## Documentation

- [Example workspace](examples/README.md): what the kit creates and what an
  agent wrote in it, with the recorded session.
- [Architecture](docs/architecture.md): the pieces and why each is a hook, a
  skill, an agent or a script.
- [The second brain](docs/second-brain.md): the contract, and how to adopt it
  on an existing folder.
- [Testing](docs/testing.md): the 52 tests, what each one proves and what no
  test covers.
- [Evaluation](docs/evaluation.md): the scorecard, the behavioural protocol
  and its known threats to validity.
- [Design decisions](docs/decisions/): short records of the choices made.
- [Prior art](docs/prior-art.md): the projects and documents this builds on.
- [Roadmap](docs/roadmap.md).

## Author

Miguel Ángel Arquero · [GitHub](https://github.com/marcherramos) ·
[LinkedIn](https://www.linkedin.com/in/miguel-angel-arquero-ramos-156a1250/)

## License

[MIT](LICENSE)

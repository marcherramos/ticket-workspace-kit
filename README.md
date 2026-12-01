# ticket-workspace-kit

[![ci](https://github.com/marcherramos/ticket-workspace-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/marcherramos/ticket-workspace-kit/actions/workflows/ci.yml)

One workspace per ticket for platform and DevOps work with [Claude Code](https://code.claude.com/docs).

One command turns a ticket key into a ready-to-work folder: the agent knows
which ticket it is on, reads it, breaks it into verifiable tasks, has guard
rails for commands that touch real infrastructure, and is linked to a shared
knowledge base it can navigate without being told how it is organised.

> **Status: proof of concept, work in progress (v0.1).**
> The parts marked *working* below are covered by tests and by a mechanical
> scorecard. Whether the kit makes an agent do better work than no kit at all
> has **not been measured yet**; the protocol for measuring it is written in
> [docs/evaluation.md](docs/evaluation.md). Do not read more into this
> repository than that.

## Why

Agents are good at the task in front of them and bad at everything around it:
what the ticket really asked, what the team already knows, which command is
safe to run, and whether "done" was ever checked. In a platform team that
surrounding context is most of the job.

The kit puts that context in files and enforces the parts that matter with
hooks instead of prose:

- **One ticket, one workspace.** No context bleeding between tickets; the
  folder is the unit of work and can be archived when the ticket closes.
- **Read before planning.** A skill snapshots the ticket and proposes tasks
  with acceptance criteria that can be checked by running something. It
  proposes and stops; a person approves.
- **Verified means executed.** A separate verifier agent runs the checks and
  returns a verdict per criterion. It has no edit or write tools, and its
  instructions forbid applying or pushing.
- **Dangerous commands ask first.** `terraform apply`, `kubectl delete`,
  `helm upgrade`, `git push --force`, a playbook run, an image push and any
  Atlassian call that is not a plain read become an explicit confirmation.
- **A second brain that explains itself.** A shared folder with a contract
  (`AGENTS.md`), generated indexes and a linter, so an agent that has never
  seen it can find old knowledge and file new knowledge in the right place.
  It also holds the house standards: which linters are mandatory per
  technology and where their shared configuration lives.
- **An environment per ticket.** Each workspace has its own Python `.venv`
  and its own checkout of every repository, so dependencies and branches never
  leak between tickets.
- **Profiles for the kind of work.** Terraform, containers (Docker or Podman),
  Ansible, Kubernetes, CI/CD and scripting. Each brings its rules and the
  validator that runs when a matching file is edited. The agent is told at the
  start of the session which of those tools this machine actually has.

## Quick start

Requirements: Python 3.11+, Git, [Claude Code](https://code.claude.com/docs).
Optional: the [`gh` CLI](https://cli.github.com/) to clone repositories by
`owner/name`, a Jira Cloud site for live tickets, and the command-line tools
of the profiles you use (see [Profiles](#profiles)). Nothing breaks when a
tool is missing: its check is skipped and the agent is told it could not run.

The commands below are for bash (on Windows, Git Bash). In PowerShell, put
each command on one line without the trailing `\`.

```bash
git clone https://github.com/marcherramos/ticket-workspace-kit
cd ticket-workspace-kit

# Offline demo: a fictional ticket and a fresh example brain
python bin/new-workspace.py PLAT-123 \
  --dest ~/work \
  --brain ~/brain --init-brain \
  --profile terraform \
  --ticket-file examples/tickets/PLAT-123.json

code ~/work/PLAT-123/PLAT-123.code-workspace
```

Start Claude Code in the workspace and run `/ticket`.

To see the result without running anything, open
[`examples/`](examples/README.md): a committed workspace for this same ticket,
with the snapshot and the tasks an agent wrote and the session that produced
them.

With a real Jira Cloud ticket, drop `--ticket-file`, then run `/mcp` once
inside Claude Code to sign in to Atlassian (OAuth; no token is stored in the
workspace). Add `--repo owner/name` for each repository the ticket touches.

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
and a skill (rules, as prose). Adding one needs no code. The container runtime
is detected when the workspace is created and recorded in `.workspace.json`.

### The Python environment

Every workspace gets a `.venv` (skip it with `--no-venv`). VS Code uses it as
the interpreter, and the workspace rules tell the agent to install and run
Python only through it and to record dependencies in `requirements.txt`.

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
one bare clone kept in a shared cache (`~/.cache/ticket-workspace-kit/repos`,
or `--cache`), so a new ticket on a large repository takes seconds and no
extra disk for history. The branch starts from the freshly fetched default
branch; if the branch already exists on the remote, it is continued. Git
refuses to open the same branch in two workspaces, which is the behaviour you
want. Use `--branch` for a different name and `--clone` for a plain full
clone instead of a worktree.

## What a workspace contains

```text
PLAT-123/
├── CLAUDE.md                  rules of the workspace (about 70 lines, always loaded)
├── PLAT-123.code-workspace    VS Code multi-root: the ticket and the brain
├── .workspace.json            ticket, profiles, repos, path of the brain
├── .mcp.json                  Atlassian remote MCP server, no credentials
├── ticket.md                  snapshot written by /ticket
├── tasks/                     one file per task: goal, criteria, evidence
├── .venv/                     Python environment of this ticket
├── repos/                     the repositories in scope, on the ticket's branch
└── .claude/
    ├── skills/ticket          read the ticket, propose the breakdown
    ├── skills/task            create and move tasks
    ├── skills/profile-*       rules for the kind of work (Terraform, Ansible…)
    ├── profiles/*.json        validators and tools of each installed profile
    ├── agents/verifier.md     read-only verification by execution
    └── hooks/                 session start, guard, validate
```

## What works today

| Piece | State | How it is checked |
|---|---|---|
| `new-workspace.py`: scaffold, profiles, brain link, idempotent re-run | working | unit tests, scorecard A1-A2 |
| One worktree and branch per ticket from a shared cache; parallel tickets on the same repository | working | 7 unit tests against a local remote, plus one manual run with `gh` against a private GitHub repository |
| Python `.venv` per workspace, wired into VS Code | working | unit test that runs the environment's own `python` and `pip` |
| Session-start hook: ticket, task board, installed and missing tools, brain entry points | working | unit tests, scorecard A4, A7 |
| Guard hook: asks before destructive commands | working | unit tests on 48 commands, scorecard A7 |
| Guard hook: asks before any Atlassian tool that is not a read | working against the **documented** tool names | unit tests on 18 tool names taken from Atlassian's documentation; not checked against a live server |
| Validate hook: runs the profile's validator on edited files, by name or by path | working | unit tests with a stub validator |
| Six profiles: installation, validators and tool lists | working as data | unit test; **the validators themselves were not run** (only `docker` of their tools is installed on the development machine) |
| Second-brain contract, generated indexes, `brain_lint.py`, adopting an existing folder | working | unit tests, scorecard A11 |
| Hooks inside a real Claude Code session | working | one headless session: start context injected, `terraform apply` intercepted |
| Skills `ticket` and `task`, `verifier` agent, end to end | **two recorded runs, not a measurement** | one ticket carried through to committed, tested code; defects listed in [evaluation](docs/evaluation.md#end-to-end-run) |
| The six profile skills | written, **behaviour not measured** | front matter only (scorecard A5); `scripting` was in use during the end-to-end run |
| Atlassian MCP against a live Jira | **not tested here** | endpoint responds; OAuth flow needs a Jira Cloud site |
| Skills `repo` and `close-ticket`, an observability profile | not built | see [roadmap](docs/roadmap.md) |

## Scorecard

```bash
python scripts/scorecard.py
```

Thirteen deterministic checks, weighted like the OpenSSF Scorecard risk
levels: clean install, idempotency, every skill and script named in the
instructions exists, always-loaded context within budget, hooks decide
correctly on a fixed command set, no credentials in MCP configuration, no
private data in the repository. It runs in CI on pushes to `main` and on pull requests, where any score below
100 fails the build.

It answers "is the kit well formed?". It does not answer "does the kit help?".
That needs the with-kit versus without-kit runs described in
[docs/evaluation.md](docs/evaluation.md), which are defined but not yet run.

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

## Limitations

- Built for Claude Code. The brain contract is tool-neutral (`AGENTS.md`); the
  hooks, skills and agent are not.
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

## Author

Miguel Ángel Arquero · [GitHub](https://github.com/marcherramos) ·
[LinkedIn](https://www.linkedin.com/in/miguel-angel-arquero-ramos-156a1250/)

## License

[MIT](LICENSE)

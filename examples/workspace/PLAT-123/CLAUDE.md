# Ticket workspace

This folder is the workspace for **one ticket**. Everything the work needs lives
here or in the linked second brain. `.workspace.json` says which ticket, which
profiles and where the brain is.

## How work flows

1. **Read the ticket first.** Run `/ticket`. It snapshots the ticket into
   `ticket.md`, checks the brain for prior knowledge and proposes tasks. It
   proposes and stops: the user approves the breakdown.
2. **Work task by task.** Tasks are files in `tasks/` (format in
   `tasks/README.md`). Use `/task` to create or update them. One task in
   `doing` at a time.
3. **Verify by running, not by reading.** Before a task goes to `done`,
   delegate to the `verifier` agent. It executes the checks and returns a
   verdict per acceptance criterion. You fix what it finds; it never edits.
4. **Leave the knowledge behind.** When the ticket closes, write what a future
   engineer needs into the brain, following the brain's own `AGENTS.md`.

## Hard rules

- **Never apply, destroy or delete real infrastructure without the user's
  explicit confirmation in this session.** A hook asks before `terraform
  apply/destroy`, `kubectl apply/delete`, `helm upgrade/uninstall` and
  `git push --force`. Do not work around it.
- **Never write to Jira or Confluence without confirmation.** Reading is free;
  every other Atlassian call is asked first.
- **No secrets in files.** Not in tasks, not in the brain, not in `.mcp.json`.
  Reference where a secret lives; never copy its value.
- **Do not fill gaps with plausible guesses.** If the ticket does not say it
  and the brain does not have it, write it down as an open question in
  `ticket.md` and ask.
- **"Done" means verified.** A task without executed evidence is not done; say
  it is unverified instead.
- **Python runs in the workspace's own environment.** Use `.venv` for every
  script, test and `pip install`; never install into the system Python. Put
  what you install in `requirements.txt` so the next person can repeat it.
- **Use the tools this machine has.** The session-start context lists which
  profile tools are installed and which container runtime to use (`docker` or
  `podman`). If a check needs a tool that is missing, say it could not run.
- **Stay on the ticket's branch.** Each folder in `repos/` is a checkout on
  the branch named in `.workspace.json`. Other tickets have their own
  checkouts; never switch branches here to work on something else.
- **Stay inside the ticket.** Work that the ticket does not ask for becomes a
  note under "Out of scope" in `ticket.md`, not a task.

## The second brain

- It is a shared folder outside this workspace. Its path is in
  `.workspace.json` (`brain`).
- **Read `AGENTS.md` and `index.md` at its root before anything else there.**
  They explain the layout; do not assume one.
- Follow links from the indexes instead of reading the whole folder.
- `standards/` holds the house rules for code: which linters and
  configurations are mandatory per technology. They override a profile's
  defaults.
- `company/tools.md` lists the internal portals and how to request things
  (access, environments, certificates). Check it before telling the user to
  "ask someone".

## Layout of this workspace

| Path | What it is |
|---|---|
| `ticket.md` | Snapshot of the ticket, open questions, out of scope |
| `tasks/` | One file per task, with acceptance criteria and evidence |
| `repos/` | The repositories this ticket touches, each on this ticket's branch |
| `.venv/` | Python environment of this ticket |
| `scratch/` | Throwaway files; never referenced from tasks |
| `.claude/` | Skills, the verifier agent, hooks and installed profiles |

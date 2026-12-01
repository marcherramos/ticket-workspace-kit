# Changelog

Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [0.1.0] - 2026-12-01

First public version. Proof of concept.

### Added

- `bin/new-workspace.py`: one workspace per ticket, with profiles, a link to
  the second brain and an offline ticket file. Inputs are validated before
  anything is created, and a second run overwrites nothing.
- Repositories checked out as git worktrees on a branch named after the
  ticket, from a bare clone shared by all workspaces, so several tickets can
  work on the same repository at the same time (`--repo`, `--branch`,
  `--clone`, `--cache`).
- A Python environment (`.venv`) per workspace, set as the interpreter in the
  VS Code workspace (`--no-venv` skips it).
- Workspace template: instructions, the `ticket` and `task` skills, the
  `verifier` agent, and three hooks (session start, guard, validate).
- Profiles `terraform`, `containers` (Docker or Podman), `ansible`,
  `kubernetes`, `cicd` and `scripting`. Validators select files by name or by
  path.
- Second-brain template with a contract, generated indexes, an example house
  tools directory, linter standards per technology and `brain_lint.py`;
  `--init-brain` for a new brain and `--adopt-brain` for an existing folder.
- Mechanical scorecard (13 checks) with tests that seed defects into the kit.
- `examples/workspace/PLAT-123`: a committed workspace with the output of a
  recorded agent session, kept in sync with the installer by a test.
- `docs/testing.md`: every test and what it proves, checked against the suite.
- Evaluation protocol for with-kit versus without-kit runs (not yet run).

### Known gaps

- Behaviour of the skills and the agent has not been measured.
- Not tested against a live Jira Cloud site.
- The profiles' validators have not been run with the real tools.

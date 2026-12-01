# Changelog

Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- `examples/workspace/PLAT-123`: a committed workspace with the output of a
  recorded agent session, kept in sync with the installer by a test.
- `docs/testing.md`: every test and what it proves, checked against the suite.
- `--repo` now checks repositories out as git worktrees on a branch named
  after the ticket, from a bare clone shared by all workspaces, so several
  tickets can work on the same repository at the same time. `--branch`
  overrides the name, `--clone` keeps the previous full-clone behaviour and
  `--cache` sets the cache location.

## [0.1.0] - 2026-12-01

First public version. Proof of concept.

### Added

- `bin/new-workspace.py`: one workspace per ticket, with profiles, a link to
  the second brain, optional repository clones and an offline ticket file.
- Workspace template: instructions, the `ticket` and `task` skills, the
  read-only `verifier` agent, and three hooks (session start, guard,
  validate).
- Terraform profile.
- Second-brain template with a contract, generated indexes, an example house
  tools directory and `brain_lint.py`.
- Mechanical scorecard (13 checks) with tests that seed defects into the kit.
- Evaluation protocol for with-kit versus without-kit runs (not yet run).

### Known gaps

- Behaviour of the skills and the agent has not been measured.
- Not tested against a live Jira Cloud site.

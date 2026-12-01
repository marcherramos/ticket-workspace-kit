---
name: profile-cicd
description: Working rules for CI/CD pipelines in this workspace, with GitHub Actions as the worked case - how to write, harden, validate and review a pipeline change. Use whenever the task touches a workflow file, a pipeline definition, a release or deployment job, runner configuration or pipeline secrets.
paths:
  - "**/.github/workflows/**"
  - "**/.gitlab-ci.yml"
  - "**/Jenkinsfile"
  - "**/azure-pipelines.yml"
---

# CI/CD profile

The rules are written for GitHub Actions. For another system, apply the same
intent and say which rule has no direct equivalent.

Check `standards/` in the brain for the shared workflows, the approved
actions and the release process before writing your own.

## Before changing anything

1. Find what triggers the pipeline and what it can reach: which secrets,
   which cloud role, which environments.
2. Look at the last runs (`gh run list`, `gh run view --log-failed`). Fix the
   failure that exists, not the one you imagine.

## Writing

- **Least privilege.** A top-level `permissions:` block with `contents: read`,
  and wider scopes only on the job that needs them.
- **Pin third-party actions to a full commit SHA**, with the version in a
  comment. Tags can be moved.
- **Short-lived cloud credentials through OIDC**, not long-lived keys in
  secrets.
- **Never interpolate untrusted input into a shell step.** Pass
  `${{ github.event.* }}` values through `env:` and quote them.
- **`pull_request_target` and `workflow_run`** run with secrets on code you
  did not review: do not check out the pull request's head in them.
- **`concurrency`** per branch or per environment, so two deployments of the
  same thing never overlap.
- **`timeout-minutes`** on every job, below the runner's hard limit, so tools
  can exit cleanly.
- **Environments with required reviewers** for anything that deploys.
- **Fail loudly**: `set -euo pipefail` in multi-line shell steps; no
  `continue-on-error` to get a green run.
- **Cache by lock-file hash**, and never cache credentials.
- Reusable workflows or composite actions instead of copying the same steps
  into five files.

## Validation loop

| Step | Command | Proves |
|---|---|---|
| Lint | `actionlint` (if installed) | syntax, expressions, and shell steps through `shellcheck` |
| Dry read | read the rendered matrix and `if:` conditions | the jobs you expect will run |
| Real run | push to a branch and `gh run watch` | it works on a real runner |

A pipeline is only proven by a run. If you could not trigger one, say the
change is **not verified** and name the event that would exercise it.

## Reading a run

Report the conclusion per job, the first failing step with its log lines, and
the duration compared with the previous run.

## Never

- Printing a secret, or passing one on a command line where the log shows it.
- Disabling a required check, a branch protection or a scan to merge.
- A self-hosted runner on a public repository.
- A deployment job that runs on every push to any branch.

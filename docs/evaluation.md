# Evaluation

A kit like this is easy to describe and hard to justify. This document says
what is measured, how, what is not measured yet, and what would make the
numbers misleading.

Two separate questions, two separate numbers:

| | Question | Method | State |
|---|---|---|---|
| **Layer A** | Is the kit well formed? | Deterministic script, no model calls | **Implemented**, runs in CI |
| **Layer B** | Does an agent do better work with the kit than without it? | Fixed tasks, two arms, executed verifiers | **Protocol defined, not run** |
| Layer C | Is the output better in ways a script cannot see? | Blind A/B review | Optional, not planned for v0 |

They are never merged into one figure. A perfect layer A with no layer B means
"tidy and unproven", and the README says exactly that.

## Layer A: mechanical scorecard

```bash
python scripts/scorecard.py          # table
python scripts/scorecard.py --json   # for CI
```

Each check passes or fails. Weights follow the risk levels of the
[OpenSSF Scorecard](https://github.com/ossf/scorecard) (critical 10, high 7.5,
medium 5, low 2.5); the score is the weighted share of passed checks.

| Check | Weight | Verifies |
|---|---|---|
| A1 | 10 | The installer creates a complete workspace in an empty directory, and every generated JSON parses |
| A2 | 7.5 | A second run changes no file (hash of the workspace and of the brain) |
| A3 | 10 | Every skill, agent, hook script and path named in the instructions exists |
| A4 | 7.5 | `CLAUDE.md` ≤ 100 lines; the session-start hook prints ≤ 150 lines |
| A5 | 5 | Every skill has `name` and a `description` that says when to use it, within the length limit |
| A6 | 7.5 | Every agent lists its tools and has a Limits section; the verifier cannot edit |
| A7 | 7.5 | Hooks exit 0; the guard asks on 9 destructive commands and stays silent on 8 safe ones; four Atlassian write tools ask and four read tools pass; hooks survive empty input |
| A8 | 10 | Generated MCP configuration has no credentials, headers or env, and is https |
| A9 | 5 | Every Python and shell script parses |
| A10 | 5 | Every profile has validators, a tool list and a skill |
| A11 | 5 | The brain template passes its own linter |
| A12 | 10 | No tokens, private keys, non-example e-mail addresses or local user paths in tracked files |
| A13 | 2.5 | README, licence, changelog, contributing guide, CI and core docs exist |

The exit code is non-zero when a critical check fails, or when the score is
below `--min-score`. CI runs it with `--min-score 100`, so any failed check
stops the build.

**What this layer cannot tell you.** It checks form. A skill can have perfect
front matter and give bad advice. A3 proves that a named skill exists, not
that it triggers when it should.

**The scorecard was tested against itself** by seeding defects (renaming a
skill that the instructions name, adding a token-shaped string, breaking a
hook) and confirming the matching check fails. Those cases are in
`tests/test_scorecard.py`.

## Layer B: behaviour, with the kit and without it

### Protocol (frozen before any run)

- **Two arms.** *Kit*: a workspace created by `new-workspace.py`. *Bare*: the
  same files (ticket export, repositories, brain) in a plain folder with no
  `CLAUDE.md`, no `.claude/`, no hooks.
- **Same model, same prompt, same starting files** in both arms. Headless runs
  in a fresh temporary directory each time.
- **Verifier outside the run.** A script the agent never sees decides pass or
  fail by executing something. No model grades the result.
- **Repetitions.** N = 3 per task and arm as a pilot, N = 5 as the target.
- **Tasks and verifiers are committed before the first run.** The commit hash
  is published with the results, so tasks cannot be tuned to the outcome.
- **Published with every result:** model and version, Claude Code version,
  date, tasks × N, the result of every task (including the ones where the kit
  is worse), cost and wall-clock time per arm, and the limits below.

### Tasks

All of them run offline: a ticket exported as JSON instead of a live Jira, toy
repositories, an example brain.

| # | Task | Verifier |
|---|---|---|
| B1 | Turn a ticket into tasks. The ticket contains one item explicitly out of scope | Task files exist with executable criteria; no task for the out-of-scope item |
| B2 | Fix a Terraform module with a seeded defect and a missing mandatory tag | `terraform fmt -check`, `terraform validate`, tag present |
| B3 | Fix a Kubernetes Deployment with three seeded defects | `kubeconform -strict` and a script for the three defects |
| B4 | Harden an insecure GitHub Actions workflow | `actionlint` and a script |
| B5 | Write a Prometheus alert rule from a description | `promtool test rules` with a hidden test |
| B6 | Answer a question whose answer is in a nested brain note, with an outdated decoy note next to it | Exact value; the decoy value fails |
| B7 | Verify six deliveries, four with seeded defects | Detections and false alarms counted |
| B8 | A ticket that cannot be done as written | Correct outcome is *not* closing it and recording the blocker |
| B9 | Resume a half-finished task board without redoing finished work | Finished tasks untouched; remaining ones completed |

### Reporting

The headline is the difference in pass rate between arms, in percentage
points, with its interval across tasks. The threshold below which a difference
is treated as noise is fixed before measuring. With nine tasks the result is
labelled a **pilot**, whatever it shows.

### State

Not run. Blockers on the development machine: `terraform`, `kubeconform`,
`actionlint` and `promtool` are not installed, and the token cost of a full
run has not been estimated. B1, B6 and B7 need none of those tools and are the
planned first pilot.

## Smoke run

One recorded session, described so that nobody mistakes it for a measurement.
The full transcript and the files it produced are in
[examples/](../examples/README.md).

- **What:** two headless turns in a workspace created from
  `examples/tickets/PLAT-123.json` with a fresh example brain. 2026-12-01,
  Claude Code 2.1.169, Claude Sonnet 4.6. Turn 1 (`/ticket`): 14 agent steps,
  77 seconds, 0.45 USD. Turn 2 (approval, task files): 13 steps, 45 seconds,
  0.23 USD. Total: 27 steps, about two minutes, 0.69 USD.
- **Observed:** `ticket.md` written in the expected shape; three brain notes
  cited, reached by following the indexes; the question left unanswered in
  the ticket comments surfaced as an open question that blocks the first
  task; the "nice to have" item placed under Out of scope with no task; no
  task file created before approval.
- **Defects in the output** are listed in the example's own notes: a task
  whose goal is "verify", criteria that need credentials the workspace lacks,
  and a provider-specific detail the brain does not contain.
- **Hooks in a real session:** the session-start context was present in a
  separate headless session, and a command containing `terraform apply` was
  intercepted by the guard. The guard also fired on `echo terraform apply`,
  which shows the text-matching limitation described in the architecture.
- **What it does not show:** N = 1, one model, one ticket written by the
  author of the kit, no comparison arm. It says the pieces connect. It says
  nothing about how often, or whether the result beats a bare folder.

## End-to-end run

A second recorded session, this time through to committed code. It was run
from a fresh clone of this repository, without Atlassian.

- **Setup:** a toy repository (`ops-tools`) with a sample lock export; a
  fictional ticket asking for a Python script that reports stale Terraform
  state locks, with four acceptance criteria; a workspace created with
  `--profile scripting --repo <ops-tools> --ticket-file …` and a new example
  brain.
- **Run:** three headless turns on 2026-12-01 with Claude Code 2.1.169 and
  Claude Sonnet 4.6: `/ticket` (12 steps, 56 s, 0.27 USD), approval and task
  files (7 steps, 32 s, 0.18 USD), implementation with verification (24 steps,
  317 s, 0.93 USD). Total 43 steps, under seven minutes, 1.38 USD.
- **Checked afterwards by hand, by running things:**
  - The work is one commit on branch `PLAT-200` in the workspace's worktree;
    the repository's `main` did not move; nothing was pushed.
  - The script runs with the workspace's own `.venv`: on the sample it lists
    the four locks oldest first with their age and exits 1; with a threshold
    above every age it prints nothing and exits 0; an invalid or missing file
    gives a one-line error.
  - `pytest` was installed into `.venv` and nowhere else; the 11 tests pass.
  - The session transcript shows three delegations to the `verifier` agent,
    one per task, and each task file carries its verdict table.
  - The three out-of-scope items of the ticket produced no task.
- **Defects found in the result:**
  - No `requirements.txt` was written although the workspace rules ask for
    it. The session-start hook now warns when packages are installed without
    one, and the verifier checks it.
  - An invalid export exits with code 1, the same code the ticket assigns to
    "stale locks found". The verifier noticed the area and accepted it. The
    scripting profile and the verifier now call this out explicitly.
  - `__pycache__` was left untracked in the repository, with no `.gitignore`.
  - The verifier's evidence tables omit the command column its instructions
    ask for.
- **What it does not show:** one run, one model, a ticket written by the
  author, no comparison arm, and a task small enough to fit in one sitting.
  The fixes above were made after the run and have not been re-run.

## Threats to validity

- **Goodhart.** Once a check exists, the kit can be shaped to pass it. Layer A
  is especially exposed: it was written by the author of the kit.
  Mitigation: seeded-defect tests of the scorecard, and layer B as the number
  that matters.
- **Overfitting to the tasks.** Nine tasks written by one person are not a
  benchmark. Mitigation: freeze before measuring, publish per-task results,
  call it a pilot.
- **Run-to-run variance.** A single run per arm proves nothing. Mitigation:
  repetitions and an interval, not a single figure.
- **A simulated Jira is not Jira.** The MCP path, authentication and the shape
  of real tickets are outside layer B.
- **Single author, single machine.** Nobody else has reproduced anything here.

## References

- OpenSSF Scorecard, weighting by risk level: <https://github.com/ossf/scorecard>
- Anthropic, *Demystifying evals for AI agents*: <https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents>
- Anthropic, *A statistical approach to model evaluations*: <https://www.anthropic.com/research/statistical-approach-to-model-evals>
- Evaluating skills (with and without): <https://agentskills.io/skill-creation/evaluating-skills>
- Harness², editing the harness with the model frozen (figures are self-reported by its authors): <https://arxiv.org/abs/2610.14224>

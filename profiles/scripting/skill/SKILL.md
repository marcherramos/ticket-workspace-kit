---
name: profile-scripting
description: Working rules for operational scripts in Python and shell in this workspace - how to write, test and hand over automation that other engineers will run. Use whenever the task asks for a script, a small tool, a one-off data fix, a cron job, or touches .py or .sh files outside an application codebase.
paths:
  - "**/*.sh"
  - "**/*.py"
---

# Scripting profile

## The workspace's Python environment

Every workspace has its own `.venv`. Use it for everything:

```bash
.venv/bin/python -m pip install <package>     # Linux and macOS
.venv/Scripts/python -m pip install <package> # Windows
```

- Never `pip install` into the system Python and never use `sudo pip`.
- After installing, write the dependency to `requirements.txt` with its
  version. A script nobody else can run is not finished.
- Linters and test tools (`ruff`, `pytest`) are installed into `.venv` as
  well.

Check `standards/` in the brain for the house linters and their configuration
before using defaults.

## Choosing the language

Shell for gluing a few commands together. Python as soon as there is a loop
over data, JSON, an HTTP call, error handling worth the name, or more than
about thirty lines.

## Writing a script someone else will run

- **Dry run by default** for anything that changes or deletes. The real run
  needs an explicit flag (`--apply`).
- **Idempotent**: running it twice leaves the same result as running it once.
- **Says what it will do before doing it**, and what it did at the end, with
  counts.
- **Arguments, not edits**: no constants to change inside the file. `--help`
  explains every option.
- **Exit codes mean something**: zero only when everything succeeded, and a
  different code for each outcome a caller must tell apart. If 1 means
  "found something", a bad input file is 2, not 1.
- **Leave the repository clean**: `__pycache__`, virtual environments and
  local outputs go in `.gitignore`, not in `git status`.
- **No secrets in the script or its arguments.** Read them from the
  environment or the secret manager.
- **Timeouts and retries with backoff** on every network call.
- Shell: `set -euo pipefail`, quote every expansion, `mktemp` for temporary
  files and a `trap` to remove them.
- Python: `argparse`, `pathlib`, `subprocess.run([...], check=True)` with a
  list and never `shell=True` on input you did not write, logging instead of
  bare prints for anything long-running.

## Validation loop

| Step | Command | Proves |
|---|---|---|
| Lint (shell) | `shellcheck script.sh` | quoting and portability mistakes |
| Lint (Python) | `ruff check script.py` | unused names, obvious bugs |
| Tests | `python -m pytest` or `python -m unittest` | the logic, on fixtures |
| Dry run | the script without `--apply` | it selects what you expect |
| Second run | the script twice on a test target | idempotence |

Test against a copy or a fixture. If the only way to test is production, say
so and stop.

## Never

- Deleting based on a pattern without printing the matches first.
- `curl … | sh`.
- Parsing the output of `ls`, or `rm -rf "$VAR/"` with a variable that can be
  empty.
- Catching every exception to keep going.

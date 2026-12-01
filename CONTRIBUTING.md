# Contributing

This is a proof of concept maintained by one person. Issues and small pull
requests are welcome; large redesigns are better discussed in an issue first.

## Before opening a pull request

```bash
python -m unittest discover -s tests -v
python brain-template/_tools/brain_lint.py
python scripts/scorecard.py
```

All three must pass. If you add, rename or remove a test, update
[docs/testing.md](docs/testing.md): a test fails when the two disagree. If you
change the template, run `python scripts/build-example.py` to refresh the
committed example. They need Python 3.11+ and Git, nothing else.

## Ground rules

- **Standard library only** for scripts and hooks. A hook that needs `pip
  install` is a hook that will not run on someone's machine.
- **A hook must never break a session.** Catch its own errors and exit 0,
  unless it is deliberately reporting a problem with the user's file.
- **If the instructions name it, it must exist.** Scorecard check A3 enforces
  this.
- **Keep the always-loaded text short.** `template/CLAUDE.md` has a budget of
  100 lines. To add a rule, consider which one to remove, or whether it
  belongs in a skill or a hook.
- **A new check needs a test that makes it fail.** See
  `tests/test_scorecard.py`.
- **No real company data** in examples: fictional names and `example.com`.

## Adding a profile

Create `profiles/<name>/profile.json` with at least one validator and the
list of `tools` it relies on, and `profiles/<name>/skill/SKILL.md` with
`paths` globs. A validator selects files with `glob` (file name) or
`path_glob` (whole path, for YAML that is only recognisable by its folder). No code changes are
needed. Keep the skill to rules a senior engineer would actually enforce in
review.

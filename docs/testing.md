# Testing

What is tested, how to run it, the current state, and what no test covers.

## How to run

```bash
python -m unittest discover -s tests -v      # all tests, about 30 seconds
python brain-template/_tools/brain_lint.py   # the brain template is consistent
python scripts/scorecard.py                  # mechanical scorecard
python scripts/build-example.py --check      # the committed example is current
```

Requirements: Python 3.11+ and Git. No packages to install, no network, no
model calls. Every test creates its own temporary directory and removes it.

## Current state

| | |
|---|---|
| Tests | **52**, all passing |
| Last run | 2026-12-01, locally on Windows and in CI |
| CI | GitHub Actions on pushes to `main` and on pull requests: Ubuntu and Windows, Python 3.11 and 3.13 (4 jobs) |
| Scorecard | 100/100 (13 checks) |
| macOS | not tested |

The tests exercise the real scripts as subprocesses, the way Claude Code and a
user would call them: the installer through its command line, each hook with
the JSON it receives on standard input. Nothing is mocked.

## What each test proves

### Installer (`tests/test_kit.py`, `InstallerTests`)

| Test | Proves |
|---|---|
| `test_creates_a_complete_workspace` | One command produces every file a workspace needs, and `.workspace.json` records the ticket, the profile and the ticket source |
| `test_brain_is_linked_for_the_editor_and_the_agent` | The VS Code workspace lists the ticket and the brain, the agent gets the brain as an additional directory, and an empty brain is scaffolded |
| `test_second_run_keeps_user_edits` | Running the installer again never overwrites a file the user changed, in the workspace or in the brain |
| `test_creates_a_python_environment_that_belongs_to_the_ticket` | The workspace gets a `.venv` whose own `python` and `pip` run, recorded in `.workspace.json`, set as the VS Code interpreter and excluded from Git |
| `test_no_venv_flag_skips_the_python_environment` | `--no-venv` creates none and records none |
| `test_every_profile_installs_its_rules_and_its_validators` | All six profiles install their skill, their validators and their tool list in one workspace |
| `test_mcp_config_has_no_credentials` | The generated `.mcp.json` contains only the server type and URL |
| `test_rejects_something_that_is_not_a_ticket_key` | A malformed key fails before anything is created |
| `test_rejects_an_unknown_profile` | A profile that does not exist fails with a clear message |
| `test_inputs_are_checked_before_anything_is_created` | A missing ticket file, a missing brain or an unknown profile fails without leaving a half-made workspace |
| `test_owner_name_without_the_github_cli_fails_with_instructions` | `--repo owner/name` without `gh` installed explains what to do instead of crashing (skipped where `gh` cannot be hidden from `PATH`) |

### Repositories and parallel tickets (`RepositoryTests`)

These run against a local Git repository that stands in for the remote.

| Test | Proves |
|---|---|
| `test_two_tickets_work_on_the_same_repository_on_their_own_branches` | Two workspaces on the same repository get separate working trees and branches; a commit in one is invisible in the other; both share one cached clone |
| `test_the_branch_starts_from_the_latest_default_branch` | A ticket started later begins from what was merged in the meantime, and the earlier ticket is not moved |
| `test_running_again_keeps_the_worktree_and_its_commits` | Re-running the installer does not reset work in progress |
| `test_a_branch_that_already_exists_on_the_remote_is_continued` | Work a colleague pushed on the ticket's branch is picked up instead of starting over |
| `test_the_same_branch_cannot_be_open_in_two_workspaces` | The second workspace is refused with an explanation |
| `test_a_deleted_workspace_does_not_block_recreating_it` | Deleting the folder and creating the workspace again works |
| `test_clone_mode_makes_an_independent_full_clone` | `--clone` produces a normal clone and does not use the cache |

### Adopting an existing folder as a brain (`BrainAdoptionTests`)

| Test | Proves |
|---|---|
| `test_adopting_an_existing_folder_adds_only_the_contract_and_the_linter` | `--adopt-brain` adds the contract, the log and the linter, copies none of the example sections, leaves the user's own `index.md` and notes untouched, and the linter then reports the notes that need front matter |
| `test_adopting_twice_changes_nothing` | A contract the team has rewritten is not replaced on the next run |
| `test_init_brain_refuses_a_folder_that_already_has_content` | `--init-brain` will not mix the fictional example notes into real ones, and creates no workspace |

### Session-start hook (`SessionStartTests`)

| Test | Proves |
|---|---|
| `test_reports_ticket_tasks_and_brain_entry_points` | The agent is told the ticket, that it has not been read, the state of each task, which task is done but not verified, and the brain's contract and index |
| `test_reports_the_python_environment_and_which_tools_are_missing` | The agent is told whether `.venv` is ready, which container runtime to use, and which profile tools are installed and which are not |
| `test_warns_when_installed_packages_are_not_recorded` | Packages installed in `.venv` without a `requirements.txt` produce a warning at the next session start, and the warning disappears once the file exists |
| `test_survives_a_missing_brain` | An unreachable brain is reported and the session still starts |
| `test_survives_a_corrupt_workspace_file` | A broken `.workspace.json` does not fail the hook |

### Guard hook (`GuardTests`)

| Test | Proves |
|---|---|
| `test_asks_before_destructive_commands` | Twenty-nine commands become a confirmation: Terraform `apply`, `destroy`, `import` and state edits, OpenTofu and Terragrunt, `kubectl apply`, `delete`, `patch` and `rollout restart`, Helm `upgrade`, `uninstall` and `rollback`, forced pushes including `+ref`, AWS deletions, image pushes and prunes, Ansible runs; also a destructive command followed by `; echo --dry-run`, `--dry-run=none`, and `plan && apply` |
| `test_stays_out_of_the_way_of_safe_commands` | Nineteen commands pass untouched: plans, validations, listings, client and server dry runs, container builds and runs, Ansible checks and lints |
| `test_asks_before_anything_in_atlassian_that_is_not_a_read` | Ten Atlassian tools that write or could write ask, including the generic `executeWrite` and a tool name that does not exist yet; eight read tools pass. The names come from Atlassian's documentation, not from a live server |
| `test_ignores_input_it_does_not_understand` | Empty input, invalid JSON and an empty object never crash the hook or block a call |

### Validate hook (`ValidateTests`)

These use a stub profile so they do not depend on Terraform being installed.

| Test | Proves |
|---|---|
| `test_reports_a_failing_validator_to_the_agent` | A failing validator returns exit code 2, names the validator and the file, and passes on the tool's own output |
| `test_is_silent_when_the_validator_passes` | A passing validator produces no output |
| `test_skips_files_no_validator_applies_to` | Only files matching the validator's glob are checked |
| `test_a_path_glob_validator_only_fires_inside_matching_folders` | A validator declared by path runs on `playbooks/site.yml` and not on a YAML file elsewhere |
| `test_skips_a_validator_whose_tool_is_not_installed` | A missing tool is skipped, never reported as a failure |

### Second-brain linter (`BrainLintTests`)

| Test | Proves |
|---|---|
| `test_fresh_brain_is_clean` | The template passes its own rules |
| `test_the_brain_points_to_the_house_linters` | The `standards` section is indexed and its note links each linter to its documentation |
| `test_detects_a_note_without_front_matter` | A note that cannot be indexed is an error |
| `test_detects_a_note_missing_from_its_index_and_fix_repairs_it` | A new note makes the index stale, and `--fix` adds it with its summary |
| `test_detects_a_broken_link` | A link to a note that does not exist is an error |
| `test_a_new_section_is_picked_up_without_changing_the_tool` | A folder nobody planned appears in the root index: the structure is not hard-coded |
| `test_a_section_without_description_is_an_error` | A section that does not say what belongs in it is rejected |

### The scorecard can fail (`tests/test_scorecard.py`)

Each test copies the kit, seeds one defect and checks that the matching check
reports it.

| Test | Seeded defect | Check that must fail |
|---|---|---|
| `test_the_untouched_kit_passes_every_check` | none | none: score 100 |
| `test_a_skill_named_but_not_installed_fails_a3` | a skill the instructions name is renamed | A3 |
| `test_bloated_instructions_fail_a4` | 60 extra lines in `CLAUDE.md` | A4 |
| `test_a_verifier_that_can_edit_fails_a6` | `Edit` added to the verifier's tools | A6 |
| `test_a_guard_that_no_longer_asks_fails_a7` | the guard answers `allow` | A7 |
| `test_a_credential_in_the_mcp_config_fails_a8` | an `Authorization` header in the MCP entry | A8 |
| `test_a_token_in_the_repository_fails_a12` | a token-shaped string in a document | A12 |

### Documentation stays true (`tests/test_docs.py`)

| Test | Proves |
|---|---|
| `test_every_test_is_documented_here` | Every test in the suite appears in this file, and this file names no test that does not exist |
| `test_the_documented_test_count_is_current` | The number in "Current state" matches the suite |
| `test_the_committed_example_matches_the_installer` | `examples/workspace/PLAT-123` is what the current installer produces |

## What no test covers

Stated so that a green run is not read as more than it is.

- **Agent behaviour.** No test runs a model. Whether the `ticket` skill
  proposes good tasks, whether the verifier finds real defects, whether the
  Terraform profile triggers on `.tf` files: none of this is tested. One
  recorded session is in [`examples/`](../examples/README.md); the plan to
  measure it is in [evaluation.md](evaluation.md).
- **Hooks inside Claude Code.** The tests call the hook scripts directly.
  That Claude Code loads them from `settings.json` and honours the `ask`
  decision was checked by hand in one session, not by an automated test.
- **Live services.** No test talks to Jira, Confluence or GitHub. Cloning by
  `owner/name` through `gh` was run once by hand against a private repository.
- **Real validators.** No test executes `terraform fmt`, `hadolint`,
  `ansible-lint`, `kubeconform`, `actionlint`, `shellcheck` or `ruff`. The
  profiles are tested as data (they install, they declare validators and
  tools) and the hook is tested with a stub; that each real tool accepts the
  arguments the profile passes is unverified.
- **Podman.** The runtime detection is tested only as far as the hook
  reporting a recorded value; no command was run with Podman.
- **Scorecard checks without a seeded defect.** A1, A2, A5, A9, A10, A11 and
  A13 are only shown to pass; nothing proves they can fail.
- **Concurrent writers** to the same brain, and very large brains.

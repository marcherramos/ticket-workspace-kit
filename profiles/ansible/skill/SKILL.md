---
name: profile-ansible
description: Working rules for Ansible playbooks, roles and inventories in this workspace - how to structure, lint, dry-run and review configuration changes before they reach real hosts. Use whenever the task touches a playbook, a role, an inventory, group_vars or host_vars, or asks to configure servers with Ansible.
paths:
  - "**/playbooks/**"
  - "**/roles/**"
  - "**/group_vars/**"
  - "**/host_vars/**"
  - "**/inventory/**"
  - "**/inventories/**"
  - "**/ansible.cfg"
---

# Ansible profile

Install Ansible and its linters into the workspace's `.venv`
(`pip install ansible ansible-lint yamllint`) and record them in
`requirements.txt`. Collections go in `collections/requirements.yml` with
pinned versions.

Check `standards/` in the brain for the house lint profile and the inventory
layout before applying defaults.

## Before changing anything

1. Find which inventory and which hosts the ticket is about. Production and
   non-production must be different inventory files, never a variable.
2. Run `ansible-playbook --syntax-check` and `ansible-lint` on the untouched
   code. A baseline that already fails is reported before you edit.

## Writing

- **Idempotent tasks.** A second run must report zero changes. `command` and
  `shell` need `creates`, `removes` or `changed_when`; prefer a module.
- **Fully qualified module names** (`ansible.builtin.copy`).
- **Name every task** with what it ensures, not what it runs.
- **Variables**: defaults in `roles/<role>/defaults`, environment values in
  `group_vars`. No values hard-coded in tasks.
- **Secrets through Ansible Vault or the secret manager**, referenced by
  lookup. `no_log: true` on tasks that handle them.
- **Handlers for restarts**, so a service restarts once and only on change.
- **Tags** on tasks that are useful to run alone.
- `become` only on the tasks that need it.

## Validation loop

| Step | Command | Proves |
|---|---|---|
| YAML | `yamllint .` | files parse and follow the style |
| Lint | `ansible-lint` | known bad practices |
| Syntax | `ansible-playbook <playbook> --syntax-check` | the playbook loads |
| Targets | `ansible-playbook <playbook> -i <inventory> --list-hosts` | it would touch the hosts you expect |
| Dry run | `ansible-playbook <playbook> -i <inventory> --check --diff` | what would change |
| Idempotence | run twice against a test target | second run: `changed=0` |

A dry run needs reachable hosts and credentials. If they are not available in
this session, say it was **not run** and leave the exact command. `--check`
is not a full guarantee: modules that depend on earlier changes can report
differently in a real run; say so when it applies.

For a role, test against a container started with the workspace's container
runtime rather than against a shared host.

## Reading a dry run

State the number of hosts and the `changed` count per host, and list every
task that restarts a service, changes a user or touches a firewall rule.

## Never

- `ansible-playbook` or an ad-hoc `ansible -m` against real hosts without
  confirmation (a hook asks unless the command is a check or a listing).
- `--limit all` or an unbounded host pattern on production.
- A vault password or a private key in the repository or in the workspace.
- `ignore_errors: true` to get a green run.

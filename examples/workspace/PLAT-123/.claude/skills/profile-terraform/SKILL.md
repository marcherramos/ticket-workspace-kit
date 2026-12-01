---
name: profile-terraform
description: Working rules for Terraform and OpenTofu changes in this workspace - how to structure, validate and review infrastructure code before it is proposed. Use whenever the task touches .tf or .tfvars files, a Terraform module, state, or a plan.
paths:
  - "**/*.tf"
  - "**/*.tfvars"
---

# Terraform profile

Check `standards/` in the brain for the mandatory linters, their shared
configuration and the tagging rules before applying defaults.

## Before changing anything

1. Find where the code runs from: the root module, its backend and which
   environment it targets. If more than one environment shares the code, say
   which one this ticket is about.
2. Run `terraform init -backend=false` and `terraform validate` on the
   untouched code. If the baseline is already broken, report it before
   touching it: otherwise you cannot tell your errors from old ones.

## While changing

- **Small modules side by side, not modules built on modules.** A change to a
  base module that five others inherit from is five changes.
- **One folder per environment**, not workspaces, when environments differ in
  structure and not only in size.
- **No hard-coded account ids, regions or secrets.** Variables with a
  description and a type; secrets come from the secret manager by reference.
- **Tag everything the provider lets you tag.** If the brain documents a
  tagging standard (`systems/` or `decisions/`), follow it and cite it.
- **Pin versions**: `required_version`, provider versions and module sources.
- `lifecycle { prevent_destroy = true }` on stateful resources (state buckets,
  databases) unless the ticket is about removing them.

## Validation loop

Run after every meaningful edit, in this order, and fix before moving on:

| Step | Command | Proves |
|---|---|---|
| Format | `terraform fmt -check -recursive` | style is canonical |
| Syntax and types | `terraform validate` | the configuration is internally consistent |
| Lint | `tflint` (if installed) | provider-specific mistakes |
| Security | `trivy config .` (if installed) | known misconfigurations |
| Plan | `terraform plan -out=tfplan` | what would really change |

A plan needs credentials. If they are not available in this session, say the
plan is **not run** and leave the exact command for the user. Never describe
an unrun plan as if you had seen it.

## Reading a plan

State the counts (add, change, destroy) and list **every destroy and every
replace** by resource address. A replace on a stateful resource is a stop:
ask before going on.

## Never

- `terraform apply` or `destroy` without explicit confirmation in this
  session (a hook asks as well).
- `terraform state rm/mv/push` to "make the plan clean".
- `-target` as a way of working around an error.
- Committing `*.tfstate`, `.terraform/` or a `tfplan` file.

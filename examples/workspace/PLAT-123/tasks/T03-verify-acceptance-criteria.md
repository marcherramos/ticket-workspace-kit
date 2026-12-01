---
id: T03
title: Verify all three ticket acceptance criteria
status: todo
verified: no
---

## Goal

Delegate to the `verifier` agent with the T01 and T02 task files. It runs the
checks (validate, plan, init) and returns a PASS/FAIL verdict per criterion.
All three ticket acceptance criteria must be PASS before this task is done.

## Acceptance criteria

- [ ] `terraform validate` passes in `environments/staging/` of `acme/infra-live`.
- [ ] `terraform plan` confirms versioning enabled, SSE configured, public
  access blocked, `prevent_destroy = true`, and all four mandatory tags
  (`owner=billing-team`, `cost-center=CC-4410`, `environment=staging`,
  `managed-by=terraform`).
- [ ] `backend.tf` in `acme/billing-infra` has the correct bucket and key
  (`staging/billing/terraform.tfstate`); `terraform init` succeeds.

## Evidence

## Notes

- Depends on T01 and T02 being complete.
- Do not mark done by reading the diff; the verifier must run the commands.
- Verifier does not fix anything; failures go back to T01 or T02.

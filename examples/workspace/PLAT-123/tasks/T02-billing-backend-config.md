---
id: T02
title: Deliver backend.tf for acme/billing-infra
status: todo
verified: no
---

## Goal

Write `backend.tf` at the root of `acme/billing-infra` so the billing team's
Terraform stack initialises against the staging state prefix provisioned in T01.
The file must match the platform standard for bucket, key, region, and
encryption settings.

## Acceptance criteria

- [ ] `backend.tf` contains the correct bucket reference (the existing staging
  state bucket).
- [ ] The key is `staging/billing/terraform.tfstate`.
- [ ] `terraform init` with this `backend.tf` succeeds against the provisioned
  prefix (no backend initialisation errors).

## Evidence

## Notes

- Depends on T01 being applied first (the prefix must exist before `init` can
  succeed).
- Repo: `acme/billing-infra`, file at repo root.
- Platform standard bucket, region, and encryption settings come from
  `systems/remote-state.md` in the brain.

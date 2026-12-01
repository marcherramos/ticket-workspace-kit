---
id: T01
title: Write Terraform code for the billing state prefix in staging
status: todo
verified: no
---

## Goal

In `acme/infra-live` under `environments/staging/`, add the Terraform resources
that register the billing state prefix (`staging/billing/terraform.tfstate`) in
the existing staging bucket. The existing bucket already has versioning, SSE,
and public-access blocking; this task ensures those settings are referenced or
enforced, adds `prevent_destroy` to guard the state object, and applies the
correct mandatory tags.

## Acceptance criteria

- [ ] `terraform validate` passes with no errors.
- [ ] `terraform plan` shows the correct key path `staging/billing/terraform.tfstate`.
- [ ] Plan shows versioning enabled, SSE configured, public access blocked, and `prevent_destroy = true`.
- [ ] Plan shows all four mandatory tags with correct values: `owner=billing-team`, `cost-center=CC-4410`, `environment=staging`, `managed-by=terraform`.

## Evidence

## Notes

- Repo: `acme/infra-live`, path: `environments/staging/`.
- State key layout from brain (`systems/remote-state.md`): `<environment>/<stack>/terraform.tfstate`.
- No new bucket; new prefix only in the existing staging bucket.
- Tags confirmed in PLAT-123 ticket comment (2026-11-27): cost-center=CC-4410, owner=billing-team.

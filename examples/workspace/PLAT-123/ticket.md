# PLAT-123 — Remote state for the new 'billing' stack in staging

Source: ticket.source.json · Snapshot: 2026-12-01

## What is asked

The billing team starts deploying to staging next sprint and needs a home for
their Terraform state. The platform team must provision that location following
the existing standard (versioning, server-side encryption, public access
blocked) and enable deletion protection so the state cannot be wiped by
accident. The billing repository then needs a backend configuration that points
to it. The description also mentions tagging: cost centre CC-4410, owner
billing-team.

## Acceptance criteria (from the ticket)

- State for the billing stack in staging is stored following the platform
  standard (versioning, encryption, no public access).
- The billing repository has a backend configuration that points to it.
- Resources carry the mandatory tags.

## Context found

- **Platform standard** (brain: `systems/remote-state.md`, from PLAT-087):
  one object-storage bucket per environment, versioning on, SSE with
  customer-managed key, public access blocked, native locking. State key layout:
  `<environment>/<stack>/terraform.tfstate`. Mandatory tags: `owner`,
  `cost-center`, `environment`, `managed-by = terraform`.
- **Deletion protection**: the state bucket already has `prevent_destroy`; that
  or S3 Object Lock prevents accidental deletion of the state object.
- **Folder layout** (brain: `decisions/one-folder-per-environment.md`): each
  environment is a root module in `environments/<name>/`; Terraform workspaces
  are not used.
- **Stale lock runbook** (brain: `tickets/PLAT-101.md`): a CI job killed
  mid-apply leaves a stale lock; there is a runbook for releasing it safely.
  The alert for locks > 30 min is tracked separately (mentioned in PLAT-101
  and in the "nice to have" of this ticket).
- **Tags confirmed in ticket comment** (2026-11-27): cost-center = CC-4410,
  owner = billing-team.

## Open questions

All resolved (2026-12-01):

- **New prefix or new bucket?** → New prefix in the existing staging bucket.
  State key: `staging/billing/terraform.tfstate`.
- **Billing repository?** → `acme/billing-infra`; backend file goes at the
  repo root as `backend.tf`.
- **Platform repo and path?** → `acme/infra-live`, code goes under
  `environments/staging/`.

## Out of scope

- Alert when a state lock is older than 30 minutes — explicitly noted as a
  separate item in the ticket description and in PLAT-101.
- Changes to production or other environments.
- Billing team's own Terraform stack contents.

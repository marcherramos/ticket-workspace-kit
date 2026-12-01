---
title: Terraform remote state
type: system
summary: Where Terraform state lives, how it is locked and encrypted, the mandatory tags and who owns the backend.
updated: 2026-12-01
status: current
ticket: PLAT-087
---

# Terraform remote state

Example system note (fictional).

- **Backend**: one object-storage bucket per environment, versioning on,
  server-side encryption with a customer-managed key, public access blocked.
- **Locking**: native lock file in the same bucket.
- **Layout**: `<environment>/<stack>/terraform.tfstate`.
- **Mandatory tags** on every resource: `owner`, `cost-center`, `environment`,
  `managed-by = terraform`. The cost report drops untagged resources into
  "unallocated", which is reviewed monthly.
- **Owner**: platform team. Access is requested through the access portal
  listed in [internal tools](../company/tools.md).
- **Why folders and not workspaces**: see
  [the decision](../decisions/one-folder-per-environment.md).

## Sharp edges

- A CI job killed mid-apply leaves the lock behind: see
  [the runbook](../runbooks/rotate-terraform-state-lock.md).
- The state bucket has `prevent_destroy`; removing it is a two-step change.

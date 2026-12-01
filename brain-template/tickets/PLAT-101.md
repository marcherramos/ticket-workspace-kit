---
title: PLAT-101 - CI apply jobs leave the Terraform state locked
type: ticket
summary: Killed CI jobs left stale locks; added a job timeout below the runner limit and a runbook for releasing the lock safely.
updated: 2026-12-01
status: current
ticket: PLAT-101
---

# PLAT-101 - CI apply jobs leave the Terraform state locked

Example ticket summary (fictional).

- **Asked**: plans failed for a morning because a cancelled job kept the lock.
- **Done**: job timeout set below the runner's hard limit so Terraform can
  exit cleanly; concurrency group per stack so two applies never overlap.
- **Learned**: forcing the unlock without checking for a retry caused an
  overlapping apply. Captured in
  [the runbook](../runbooks/rotate-terraform-state-lock.md).
- **Left open**: alert when a lock is older than 30 minutes.

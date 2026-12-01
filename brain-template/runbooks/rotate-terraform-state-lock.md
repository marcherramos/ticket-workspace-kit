---
title: Release a stuck Terraform state lock
type: runbook
summary: What to check before forcing a state unlock, and the exact steps when a CI job died while holding the lock.
updated: 2026-12-01
status: current
ticket: PLAT-101
---

# Release a stuck Terraform state lock

Example runbook (fictional). See [remote state](../systems/remote-state.md)
for how the backend is set up.

## When to use

`terraform plan` fails with `Error acquiring the state lock` and the lock is
older than any job that could still be running.

## Before unlocking

1. Read the lock info in the error: **who** holds it and **since when**.
2. Check the CI system for a job that matches. If one is still running, wait
   or cancel it there. Do not unlock under a running apply.
3. Confirm with the person named in the lock if it is a human.

## Steps

1. `terraform force-unlock <LOCK_ID>` from the same root module.
2. `terraform plan` and compare with the last known plan. An unexpected diff
   means the dead job applied part of its changes: stop and review.
3. Note in the ticket who held the lock and why it was released.

## What went wrong the first time

The lock was released while a retry of the job was starting, and two applies
overlapped. Step 2 of "Before unlocking" exists because of that.

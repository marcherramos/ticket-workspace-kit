---
title: One folder per environment instead of Terraform workspaces
type: decision
summary: Environments differ in structure, not only in size, so each has its own root module; workspaces were tried and dropped.
updated: 2026-12-01
status: current
ticket: PLAT-087
---

# One folder per environment instead of Terraform workspaces

Example decision (fictional).

## Decision

Each environment is a root module in `environments/<name>/` that composes
shared modules. Terraform workspaces are not used.

## Why

Workspaces assume the environments are the same shape with different sizes.
Ours are not: production has cross-region replication and a separate network
account that the others lack. Conditionals to hide those differences made the
code harder to read than two explicit folders.

## Rejected

- **Workspaces with `count` conditionals**: tried for two months; every
  production-only resource needed a guard.
- **One repository per environment**: module changes had to be released three
  times.

## Consequences

Shared modules stay small and are composed side by side. A change that must
reach every environment is applied folder by folder, lowest first.

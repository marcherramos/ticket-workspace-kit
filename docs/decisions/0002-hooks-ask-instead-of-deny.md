# 0002 - Guard hooks ask instead of denying

Status: accepted · 2026-12-01

## Context

Rules written in prose ("never apply without confirmation") are followed most
of the time. For actions on real infrastructure, most of the time is not
enough.

## Decision

A `PreToolUse` hook matches destructive commands, and any Atlassian tool
whose name does not start like a read, and returns
`permissionDecision: "ask"`. The action is not
forbidden; it needs an explicit yes from the person in the session.

## Alternatives considered

- **Deny.** Safer, but applying is a legitimate part of the job, and a hard
  block teaches people to disable the hook.
- **Prose only.** No enforcement.
- **Rely on permission settings.** They are per user and per machine; the
  hook travels with the workspace.

## Consequences

- The guard matches command text. A destructive command inside a script file
  is not seen. This is documented as a limitation, and least-privilege
  credentials remain necessary.
- The pattern list is short on purpose. Every false positive is a prompt the
  engineer learns to click through.

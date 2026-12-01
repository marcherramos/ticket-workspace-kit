#!/usr/bin/env python3
"""PreToolUse hook: ask the user before actions that are hard to undo.

It does not deny anything. It turns the call into an explicit confirmation,
because a rule written in prose is a rule the agent can forget.

It matches command text, one simple command at a time. That makes it a seat
belt, not a sandbox: see "Limitations" in the README for what it cannot see.
"""
from __future__ import annotations

import json
import re
import sys

# (pattern, why it needs a human). Each is tried against one simple command.
DANGEROUS_COMMANDS = [
    (r"\bterraform\s+(?:-chdir=\S+\s+)?(apply|destroy|import|taint|untaint)\b", "changes real infrastructure or its state"),
    (r"\bterraform\s+(?:-chdir=\S+\s+)?state\s+(rm|mv|push)\b", "rewrites Terraform state"),
    (r"\b(tofu|terragrunt)\s+(?:run-all\s+)?(apply|destroy)\b", "changes real infrastructure"),
    (r"\bkubectl\s+(?:-\S+\s+(?:\S+\s+)?)*(apply|delete|replace|patch|edit|scale|drain|cordon)\b", "changes a live cluster"),
    (r"\bkubectl\s+(?:-\S+\s+(?:\S+\s+)?)*rollout\s+(restart|undo)\b", "restarts or rolls back a workload"),
    (r"\bhelm\s+(?:-\S+\s+(?:\S+\s+)?)*(install|upgrade|uninstall|rollback)\b", "changes a live cluster"),
    (r"\bgit\s+push\b.*(--force\b|--force-with-lease\b|\s-f\b|\s\+\S+)", "rewrites remote history"),
    (r"\baws\s+\S+\s+(delete|terminate|remove)\S*", "deletes cloud resources"),
    (r"\baws\s+s3\s+(rb\b|rm\b.*--recursive)", "deletes objects or a bucket"),
    (r"\b(docker|podman)\s+(?:image\s+)?push\b", "publishes an image to a registry"),
    (r"\b(docker|podman)\s+(system|volume|image)\s+prune\b", "deletes local container data"),
    (r"\b(docker|podman)\s+volume\s+rm\b", "deletes a volume and its data"),
    (r"\bansible-playbook\b", "runs a playbook against real hosts"),
    (r"\bansible\s+(?!-)\S+.*\s-m\s", "runs an ad-hoc module against real hosts"),
]
# A dry run that changes nothing. `--dry-run=none` is a real run and does not count.
DRY_RUN = re.compile(r"--dry-run(?:=(?:client|server))?(?=\s|$)")
# Flags that turn an Ansible run into a rehearsal or a listing.
ANSIBLE_SAFE = re.compile(r"(?<!\S)--(check|syntax-check|list-hosts|list-tasks|list-tags|version)(?=\s|$)")
# Shell operators that separate one simple command from the next.
SEPARATORS = re.compile(r"\|\||&&|[;\n|&]")

# Atlassian MCP: anything that is not clearly a read asks. Tool names change
# between server versions, so the safe default is to ask.
ATLASSIAN_READ = re.compile(r"^(get|list|search|fetch|find|lookup|discover|read|executeRead|atlassianUserInfo)", re.I)


def ask(reason: str) -> None:
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": reason,
        }
    }))


def danger_in(command: str) -> str | None:
    """Return why the command needs confirmation, or None."""
    for part in SEPARATORS.split(command):
        for pattern, why in DANGEROUS_COMMANDS:
            match = re.search(pattern, part)
            if not match:
                continue
            tool = match.group(0)
            if tool.startswith(("kubectl", "helm")) and DRY_RUN.search(part):
                continue
            if tool.startswith("ansible") and ANSIBLE_SAFE.search(part):
                continue
            return why
    return None


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return
    if not isinstance(event, dict):
        return
    tool = event.get("tool_name", "")
    if tool == "Bash":
        why = danger_in((event.get("tool_input") or {}).get("command", ""))
        if why:
            ask(f"ticket-workspace-kit: this command {why}. Confirm before it runs.")
    elif tool.startswith("mcp__atlassian__"):
        action = tool.split("__", 2)[-1]
        if not ATLASSIAN_READ.match(action):
            ask("ticket-workspace-kit: this may write to Jira or Confluence. Confirm before it runs.")


if __name__ == "__main__":
    main()
    sys.exit(0)

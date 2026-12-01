#!/usr/bin/env python3
"""PreToolUse hook: ask the user before actions that are hard to undo.

It does not deny anything. It turns the call into an explicit confirmation,
because a rule written in prose is a rule the agent can forget.
"""
from __future__ import annotations

import json
import re
import sys

# (pattern, why it needs a human)
DANGEROUS_COMMANDS = [
    (r"\bterraform\s+(?:-chdir=\S+\s+)?(apply|destroy)\b", "changes real infrastructure"),
    (r"\bterraform\s+(?:-chdir=\S+\s+)?state\s+(rm|mv|push)\b", "rewrites Terraform state"),
    (r"\b(tofu|terragrunt)\s+(?:run-all\s+)?(apply|destroy)\b", "changes real infrastructure"),
    (r"\bkubectl\s+(?:-\S+\s+(?:\S+\s+)?)*(apply|delete|replace|scale|drain|cordon)\b", "changes a live cluster"),
    (r"\bhelm\s+(?:-\S+\s+(?:\S+\s+)?)*(install|upgrade|uninstall|rollback)\b", "changes a live cluster"),
    (r"\bgit\s+push\b.*(--force\b|--force-with-lease\b|\s-f\b)", "rewrites remote history"),
    (r"\baws\s+\S+\s+(delete|terminate|remove)\S*", "deletes cloud resources"),
]
ATLASSIAN_WRITE = re.compile(r"(create|update|edit|add|transition|delete|move|assign|comment)", re.I)


def ask(reason: str) -> None:
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": reason,
        }
    }))


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return
    tool = event.get("tool_name", "")
    if tool == "Bash":
        command = (event.get("tool_input") or {}).get("command", "")
        for pattern, why in DANGEROUS_COMMANDS:
            match = re.search(pattern, command)
            if match and match.group(0).startswith(("kubectl", "helm")) and "--dry-run" in command:
                continue  # client or server dry-runs change nothing
            if match:
                ask(f"ticket-workspace-kit: this command {why}. Confirm before it runs.")
                return
    elif tool.startswith("mcp__atlassian__"):
        action = tool.split("__", 2)[-1]
        if ATLASSIAN_WRITE.search(action):
            ask("ticket-workspace-kit: this writes to Jira or Confluence. Confirm before it runs.")


if __name__ == "__main__":
    main()
    sys.exit(0)

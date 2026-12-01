#!/usr/bin/env python3
"""SessionStart hook: put the state of the ticket in front of the agent.

Whatever this prints is added to the session context, so it stays short:
the ticket, the task board and the brain's entry points. It never fails the
session: on any error it prints what it could and exits 0.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAX_BRAIN_LINES = 80


def front_matter(path: Path) -> dict[str, str]:
    data: dict[str, str] = {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return data
    if not lines or lines[0].strip() != "---":
        return data
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" in line:
            key, value = line.split(":", 1)
            data[key.strip()] = value.strip()
    return data


def head(path: Path, limit: int) -> str:
    lines = path.read_text(encoding="utf-8").splitlines()
    text = "\n".join(lines[:limit])
    if len(lines) > limit:
        text += f"\n… ({len(lines) - limit} more lines in {path.name})"
    return text


def profile_tools() -> list[str]:
    tools: list[str] = []
    for profile in sorted((ROOT / ".claude" / "profiles").glob("*.json")):
        try:
            tools += json.loads(profile.read_text(encoding="utf-8")).get("tools", [])
        except (OSError, ValueError):
            continue
    return sorted(set(tools))


def unrecorded_packages(venv: Path) -> list[str]:
    """Packages installed in the workspace environment while no requirements.txt records them."""
    if (ROOT / "requirements.txt").is_file():
        return []
    names = set()
    for info in venv.glob("**/site-packages/*.dist-info"):
        names.add(info.name.split("-")[0].lower())
    return sorted(names - {"pip", "setuptools", "wheel"})


def main() -> None:
    try:
        meta = json.loads((ROOT / ".workspace.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        print("Workspace: .workspace.json is missing or invalid. Re-run new-workspace.py.")
        return

    print(f"# Workspace for ticket {meta.get('ticket', '?')}")
    profiles = ", ".join(meta.get("profiles", [])) or "none"
    repos = ", ".join(meta.get("repos", [])) or "none"
    print(f"Profiles: {profiles} | Repos: {repos}")

    venv = meta.get("venv")
    if venv:
        state = "ready" if (ROOT / venv).is_dir() else "MISSING, re-run new-workspace.py"
        print(f"Python environment: {venv} ({state}). Install and run Python only through it.")
        extra = unrecorded_packages(ROOT / venv)
        if extra:
            shown = ", ".join(extra[:8]) + ("…" if len(extra) > 8 else "")
            print(f"WARNING: packages are installed in {venv} ({shown}) but there is no requirements.txt. "
                  "Write it before the next task is marked done.")
    if meta.get("container_runtime"):
        print(f"Container runtime: {meta['container_runtime']}")
    tools = profile_tools()
    if tools:
        missing = [t for t in tools if shutil.which(t) is None]
        print(f"Profile tools installed: {', '.join(t for t in tools if t not in missing) or 'none'}")
        if missing:
            print(f"Profile tools NOT installed: {', '.join(missing)}. "
                  "Checks that need them cannot run: say so, do not guess.")

    if not (ROOT / "ticket.md").exists():
        source = "ticket.source.json" if meta.get("ticket_source") == "file" else "the Jira MCP"
        print(f"\nThe ticket has not been read yet. Run /ticket (source: {source}).")

    tasks = sorted((ROOT / "tasks").glob("T*.md"))
    if tasks:
        print("\n## Tasks")
        for path in tasks:
            fm = front_matter(path)
            unverified = fm.get("status") == "done" and fm.get("verified") != "yes"
            flag = "  <- done but NOT verified" if unverified else ""
            print(f"- [{fm.get('status', '?')}] {fm.get('id', path.stem)} {fm.get('title', '')}{flag}")
    else:
        print("\nNo tasks yet.")

    brain = meta.get("brain")
    if not brain:
        print("\nNo second brain linked to this workspace.")
        return
    brain_path = Path(brain)
    print(f"\n## Second brain: {brain}")
    if not brain_path.is_dir():
        print("WARNING: the brain folder is not reachable from this machine.")
        return
    for name in ("AGENTS.md", "index.md"):
        entry = brain_path / name
        if entry.is_file():
            print(f"\n### {name}\n{head(entry, MAX_BRAIN_LINES)}")
        else:
            print(f"\nWARNING: the brain has no {name}; its layout is not self-describing.")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        main()
    except Exception as exc:  # never block a session because of the hook
        print(f"session_start hook failed: {exc}")
    sys.exit(0)

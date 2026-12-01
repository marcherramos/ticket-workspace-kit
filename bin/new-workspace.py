#!/usr/bin/env python3
"""Create one workspace per ticket.

Usage:
    python bin/new-workspace.py PLAT-123 --brain ~/brain --profile terraform

Standard library only. Safe to run twice: existing files are never overwritten
unless --force is given.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

KIT_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = KIT_ROOT / "template"
PROFILES = KIT_ROOT / "profiles"
BRAIN_TEMPLATE = KIT_ROOT / "brain-template"
TICKET_RE = re.compile(r"^[A-Z][A-Z0-9]+-\d+$")
ATLASSIAN_MCP_URL = "https://mcp.atlassian.com/v2/mcp"


def log(msg: str) -> None:
    print(f"[new-workspace] {msg}")


def copy_tree(src: Path, dst: Path, force: bool) -> list[str]:
    """Copy src into dst without overwriting existing files. Returns created paths."""
    created = []
    for path in sorted(src.rglob("*")):
        rel = path.relative_to(src)
        target = dst / rel
        if path.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        if target.exists() and not force:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        created.append(str(rel).replace("\\", "/"))
    return created


def write_if_absent(path: Path, content: str, force: bool) -> bool:
    if path.exists() and not force:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
    return True


def available_profiles() -> list[str]:
    return sorted(p.name for p in PROFILES.iterdir() if (p / "profile.json").is_file())


def install_profile(name: str, ws: Path, force: bool) -> None:
    src = PROFILES / name
    if not (src / "profile.json").is_file():
        sys.exit(f"Unknown profile '{name}'. Available: {', '.join(available_profiles())}")
    skill_src = src / "skill"
    if skill_src.is_dir():
        copy_tree(skill_src, ws / ".claude" / "skills" / f"profile-{name}", force)
    target = ws / ".claude" / "profiles" / f"{name}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    if force or not target.exists():
        shutil.copyfile(src / "profile.json", target)


def init_brain(brain: Path) -> None:
    if (brain / "AGENTS.md").exists():
        return
    log(f"brain has no AGENTS.md; scaffolding from brain-template into {brain}")
    copy_tree(BRAIN_TEMPLATE, brain, force=False)


def clone_repo(spec: str, repos_dir: Path) -> str:
    """Clone a repository into repos/. Accepts owner/name (uses gh), a URL or a local path."""
    name = re.sub(r"\.git$", "", spec.rstrip("/\\").replace("\\", "/").split("/")[-1])
    target = repos_dir / name
    if target.exists():
        log(f"repo {name} already present, skipping clone")
        return name
    repos_dir.mkdir(parents=True, exist_ok=True)
    is_slug = re.fullmatch(r"[\w.-]+/[\w.-]+", spec) and not Path(spec).exists()
    cmd = ["gh", "repo", "clone", spec, str(target)] if is_slug else ["git", "clone", spec, str(target)]
    log("cloning: " + " ".join(cmd[:-1]))
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"Could not clone {spec}:\n{result.stderr.strip()}")
    return name


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a per-ticket workspace for Claude Code.")
    parser.add_argument("ticket", help="Ticket key, e.g. PLAT-123")
    parser.add_argument("--dest", default=".", help="Parent directory for the workspace (default: current directory)")
    parser.add_argument("--brain", help="Path to the shared second-brain folder")
    parser.add_argument("--init-brain", action="store_true", help="Scaffold the brain folder if it is empty")
    parser.add_argument("--profile", action="append", default=[], help="Work profile to install (repeatable)")
    parser.add_argument("--repo", action="append", default=[], help="Repository to clone into repos/: owner/name, URL or path (repeatable)")
    parser.add_argument("--ticket-file", help="JSON export of the ticket, for offline use without the Jira MCP")
    parser.add_argument("--no-atlassian", action="store_true", help="Do not write the Atlassian MCP entry")
    parser.add_argument("--force", action="store_true", help="Overwrite files that already exist")
    args = parser.parse_args()

    ticket = args.ticket.upper()
    if not TICKET_RE.match(ticket):
        sys.exit(f"'{args.ticket}' does not look like a ticket key (expected e.g. PLAT-123)")

    ws = Path(args.dest).expanduser().resolve() / ticket
    existed = ws.exists()
    ws.mkdir(parents=True, exist_ok=True)

    created = copy_tree(TEMPLATE, ws, args.force)
    for folder in ("tasks", "scratch", "repos"):
        (ws / folder).mkdir(exist_ok=True)
    for name in args.profile:
        install_profile(name, ws, args.force)

    brain = None
    if args.brain:
        brain = Path(args.brain).expanduser().resolve()
        if args.init_brain:
            brain.mkdir(parents=True, exist_ok=True)
            init_brain(brain)
        if not brain.is_dir():
            sys.exit(f"Brain folder {brain} does not exist. Create it or pass --init-brain.")
        if not (brain / "AGENTS.md").is_file():
            log("WARNING: the brain has no AGENTS.md, so agents cannot discover its layout. Pass --init-brain to add one.")

    repos = [clone_repo(spec, ws / "repos") for spec in args.repo]

    if args.ticket_file:
        src = Path(args.ticket_file).expanduser()
        if not src.is_file():
            sys.exit(f"Ticket file {src} not found")
        json.loads(src.read_text(encoding="utf-8"))  # fail early on invalid JSON
        if args.force or not (ws / "ticket.source.json").exists():
            shutil.copyfile(src, ws / "ticket.source.json")

    # Workspace metadata: the single place hooks and skills read from.
    meta_path = ws / ".workspace.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    meta.setdefault("created", dt.date.today().isoformat())
    meta["ticket"] = ticket
    meta["profiles"] = sorted(set(meta.get("profiles", [])) | set(args.profile))
    meta["repos"] = sorted(set(meta.get("repos", [])) | set(repos))
    meta["ticket_source"] = "file" if (ws / "ticket.source.json").exists() else "jira-mcp"
    if brain:
        meta["brain"] = brain.as_posix()
    meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8", newline="\n")

    # MCP servers. No credentials here: Atlassian authenticates with OAuth via /mcp.
    if not args.no_atlassian:
        mcp = {"mcpServers": {"atlassian": {"type": "http", "url": ATLASSIAN_MCP_URL}}}
        write_if_absent(ws / ".mcp.json", json.dumps(mcp, indent=2) + "\n", args.force)

    # Machine-specific settings (never committed): give the agent access to the brain.
    if brain:
        local = {"permissions": {"additionalDirectories": [brain.as_posix()]}}
        write_if_absent(ws / ".claude" / "settings.local.json", json.dumps(local, indent=2) + "\n", args.force)

    # VS Code multi-root workspace: the ticket folder plus the brain.
    folders = [{"name": ticket, "path": "."}]
    if brain:
        folders.append({"name": "brain", "path": brain.as_posix()})
    code_ws = {"folders": folders, "settings": {"files.exclude": {"**/.terraform": True}}}
    write_if_absent(ws / f"{ticket}.code-workspace", json.dumps(code_ws, indent=2) + "\n", args.force)

    log(f"{'updated' if existed else 'created'} {ws} ({len(created)} files written)")
    log(f"profiles: {', '.join(meta['profiles']) or 'none'} | brain: {meta.get('brain', 'not linked')} | repos: {', '.join(meta['repos']) or 'none'}")
    log(f"next: open {ticket}.code-workspace, start Claude Code and run /ticket")
    if not args.no_atlassian and meta["ticket_source"] == "jira-mcp":
        log("first time on this machine: run /mcp inside Claude Code to sign in to Atlassian")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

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
import hashlib
import json
import os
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


def create_venv(ws: Path) -> bool:
    """A Python environment that belongs to the ticket: dependencies never leak between tickets."""
    target = ws / ".venv"
    if target.exists():
        return True
    log("creating Python environment .venv")
    result = subprocess.run([sys.executable, "-m", "venv", str(target)], capture_output=True, text=True)
    if result.returncode != 0:
        reason = result.stderr.strip().splitlines()[-1] if result.stderr.strip() else "unknown error"
        log(f"WARNING: could not create .venv ({reason})")
        return False
    return True


def venv_python() -> str:
    return ".venv/Scripts/python.exe" if os.name == "nt" else ".venv/bin/python"


def container_runtime() -> str | None:
    for name in ("docker", "podman"):
        if shutil.which(name):
            return name
    return None


# What makes any folder a brain: the contract, the entry points and the linter.
BRAIN_ESSENTIALS = ("AGENTS.md", "CLAUDE.md", "index.md", "log.md", "_tools/brain_lint.py")


def init_brain(brain: Path) -> None:
    """New brain: copy the whole template, example notes included. Only into an empty folder."""
    if (brain / "AGENTS.md").exists():
        return
    if brain.exists() and any(brain.iterdir()):
        sys.exit(f"{brain} is not empty. --init-brain would mix the example notes with your content.\n"
                 "Use --adopt-brain to add only the contract, the indexes and the linter.")
    log(f"new brain: copying the example brain into {brain}")
    copy_tree(BRAIN_TEMPLATE, brain, force=False)


def adopt_brain(brain: Path) -> None:
    """Existing folder: add what is missing to make it self-describing. No example notes, nothing overwritten."""
    added = []
    for rel in BRAIN_ESSENTIALS:
        target = brain / rel
        if target.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        if rel == "index.md":  # not the template's: its generated block lists the example sections
            text = "# Brain index\n\nRead `AGENTS.md` first if you have not. Sections, with what belongs in each:\n"
            target.write_text(text, encoding="utf-8", newline="\n")
        elif rel == "log.md":
            text = ("# Log\n\nAppend-only. One line per note added or changed, newest at the bottom.\n"
                    "Format: `## [YYYY-MM-DD] added|updated|superseded | path | TICKET`\n")
            target.write_text(text, encoding="utf-8", newline="\n")
        else:
            shutil.copyfile(BRAIN_TEMPLATE / rel, target)
        added.append(rel)
    log(f"adopted {brain}: added {', '.join(added) if added else 'nothing, it was already complete'}")
    if added:
        log("next: python _tools/brain_lint.py in the brain lists the notes that still need front matter")


def require_gh(spec: str) -> None:
    if is_github_slug(spec) and shutil.which("gh") is None:
        sys.exit(f"'{spec}' looks like owner/name, which needs the GitHub CLI (gh), and gh is not installed.\n"
                 "Install it from https://cli.github.com/ or pass the repository URL instead.")


def repo_name(spec: str) -> str:
    return re.sub(r"\.git$", "", spec.rstrip("/\\").replace("\\", "/").split("/")[-1])


def is_github_slug(spec: str) -> bool:
    return bool(re.fullmatch(r"[\w.-]+/[\w.-]+", spec)) and not Path(spec).exists()


def git(args: list[str], cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess:
    result = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if check and result.returncode != 0:
        sys.exit(f"git {' '.join(args)} failed:\n{result.stderr.strip()}")
    return result


def clone_repo(spec: str, repos_dir: Path) -> str:
    """Full clone into repos/ (--clone). Accepts owner/name (uses gh), a URL or a local path."""
    name = repo_name(spec)
    target = repos_dir / name
    if target.exists():
        log(f"repo {name} already present, skipping clone")
        return name
    cmd = ["gh", "repo", "clone", spec, str(target)] if is_github_slug(spec) else ["git", "clone", spec, str(target)]
    log("cloning: " + " ".join(cmd[:-1]))
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"Could not clone {spec}:\n{result.stderr.strip()}")
    return name


def cached_repo(spec: str, cache: Path) -> Path:
    """One bare clone per repository, shared by every workspace on this machine."""
    key = hashlib.sha1(spec.encode("utf-8")).hexdigest()[:8]
    bare = cache / f"{repo_name(spec)}-{key}.git"
    if not bare.exists():
        cache.mkdir(parents=True, exist_ok=True)
        if is_github_slug(spec):
            cmd = ["gh", "repo", "clone", spec, str(bare), "--", "--bare"]
        else:
            cmd = ["git", "clone", "--bare", spec, str(bare)]
        log(f"first use of {spec}: creating shared cache {bare.name}")
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            sys.exit(f"Could not clone {spec}:\n{result.stderr.strip()}")
        # A bare clone has no remote-tracking branches; worktrees need them.
        git(["config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*"], cwd=bare)
    fetch = git(["fetch", "--prune", "origin"], cwd=bare, check=False)
    if fetch.returncode != 0:
        log(f"WARNING: could not refresh {spec} (offline?); using the cached state")
    return bare


def default_branch(bare: Path) -> str:
    out = git(["ls-remote", "--symref", "origin", "HEAD"], cwd=bare, check=False).stdout
    match = re.search(r"^ref: refs/heads/(\S+)\s+HEAD", out, flags=re.M)
    if match:
        return match.group(1)
    for candidate in ("main", "master"):
        if git(["rev-parse", "--verify", "-q", f"refs/remotes/origin/{candidate}"], cwd=bare, check=False).returncode == 0:
            return candidate
    sys.exit(f"Could not find the default branch of {bare.name}")


def add_worktree(spec: str, repos_dir: Path, cache: Path, branch: str) -> str:
    """Check the repository out into repos/ as a git worktree on the ticket's own branch.

    Two tickets can then work on the same repository at the same time: each
    has its own folder and its own branch, and they share one object store.
    """
    name = repo_name(spec)
    target = repos_dir / name
    if target.exists():
        log(f"repo {name} already present, skipping")
        return name
    bare = cached_repo(spec, cache)
    git(["worktree", "prune"], cwd=bare, check=False)  # forget worktrees of deleted workspaces

    def exists(ref: str) -> bool:
        return git(["rev-parse", "--verify", "-q", ref], cwd=bare, check=False).returncode == 0

    if exists(f"refs/heads/{branch}"):
        args, origin = ["worktree", "add", str(target), branch], "existing local branch"
    elif exists(f"refs/remotes/origin/{branch}"):
        args, origin = ["worktree", "add", "-b", branch, str(target), f"origin/{branch}"], f"origin/{branch}"
    else:
        base = default_branch(bare)
        args, origin = ["worktree", "add", "--no-track", "-b", branch, str(target), f"origin/{base}"], f"origin/{base}"
    result = git(args, cwd=bare, check=False)
    if result.returncode != 0:
        hint = ""
        if "already checked out" in result.stderr or "already used by worktree" in result.stderr:
            hint = (f"\nBranch '{branch}' is open in another workspace. Use that workspace, "
                    "or pass --branch to work on a different branch.")
        sys.exit(f"Could not create the worktree for {spec}:\n{result.stderr.strip()}{hint}")
    log(f"repo {name}: worktree on branch {branch} (from {origin})")
    return name


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a per-ticket workspace for Claude Code.")
    parser.add_argument("ticket", help="Ticket key, e.g. PLAT-123")
    parser.add_argument("--dest", default=".", help="Parent directory for the workspace (default: current directory)")
    parser.add_argument("--brain", help="Path to the shared second-brain folder")
    parser.add_argument("--init-brain", action="store_true",
                        help="Create a new brain from the example (the folder must be empty or absent)")
    parser.add_argument("--adopt-brain", action="store_true",
                        help="Make an existing folder a brain: add the contract, the indexes and the linter, no examples")
    parser.add_argument("--profile", action="append", default=[], help="Work profile to install (repeatable)")
    parser.add_argument("--repo", action="append", default=[],
                        help="Repository to bring into repos/ on the ticket's branch: owner/name, URL or path (repeatable)")
    parser.add_argument("--branch", help="Branch for the repositories (default: the ticket key)")
    parser.add_argument("--clone", action="store_true",
                        help="Make a full clone per workspace instead of a worktree from the shared cache")
    parser.add_argument("--cache", default=os.environ.get("TWK_CACHE", "~/.cache/ticket-workspace-kit/repos"),
                        help="Shared cache of bare clones used for worktrees (env TWK_CACHE)")
    parser.add_argument("--no-venv", action="store_true",
                        help="Do not create the workspace's Python environment (.venv)")
    parser.add_argument("--ticket-file", help="JSON export of the ticket, for offline use without the Jira MCP")
    parser.add_argument("--no-atlassian", action="store_true", help="Do not write the Atlassian MCP entry")
    parser.add_argument("--force", action="store_true", help="Overwrite files that already exist")
    args = parser.parse_args()

    ticket = args.ticket.upper()
    if not TICKET_RE.match(ticket):
        sys.exit(f"'{args.ticket}' does not look like a ticket key (expected e.g. PLAT-123)")

    unknown = [name for name in args.profile if not (PROFILES / name / "profile.json").is_file()]
    if unknown:
        sys.exit(f"Unknown profile '{unknown[0]}'. Available: {', '.join(available_profiles())}")
    brain = Path(args.brain).expanduser().resolve() if args.brain else None
    if (args.init_brain or args.adopt_brain) and not brain:
        sys.exit("--init-brain and --adopt-brain need --brain")
    if args.init_brain and args.adopt_brain:
        sys.exit("Use either --init-brain (new, with examples) or --adopt-brain (existing folder), not both")
    if brain and not brain.is_dir() and not args.init_brain:
        sys.exit(f"Brain folder {brain} does not exist. Create it or pass --init-brain.")
    if args.init_brain and brain.is_dir() and not (brain / "AGENTS.md").exists() and any(brain.iterdir()):
        sys.exit(f"{brain} is not empty. --init-brain would mix the example notes with your content. "
                 "Use --adopt-brain to add only the contract, the indexes and the linter.")
    if args.adopt_brain and not brain.is_dir():
        sys.exit(f"--adopt-brain needs an existing folder; {brain} does not exist")
    ticket_file = Path(args.ticket_file).expanduser() if args.ticket_file else None
    if ticket_file:
        if not ticket_file.is_file():
            sys.exit(f"Ticket file {ticket_file} not found")
        try:
            json.loads(ticket_file.read_text(encoding="utf-8"))
        except ValueError as exc:
            sys.exit(f"Ticket file {ticket_file} is not valid JSON: {exc}")
    for spec in args.repo:
        require_gh(spec)

    ws = Path(args.dest).expanduser().resolve() / ticket
    existed = ws.exists()
    ws.mkdir(parents=True, exist_ok=True)

    created = copy_tree(TEMPLATE, ws, args.force)
    for folder in ("tasks", "scratch", "repos"):
        (ws / folder).mkdir(exist_ok=True)
    for name in args.profile:
        install_profile(name, ws, args.force)

    if brain:
        if args.init_brain:
            init_brain(brain)
        elif args.adopt_brain:
            adopt_brain(brain)
        if not (brain / "AGENTS.md").is_file():
            log("WARNING: the brain has no AGENTS.md, so agents cannot discover its layout. "
                "Pass --adopt-brain to add one.")

    branch = args.branch or ticket
    cache = Path(args.cache).expanduser().resolve()
    if args.clone:
        repos = [clone_repo(spec, ws / "repos") for spec in args.repo]
    else:
        repos = [add_worktree(spec, ws / "repos", cache, branch) for spec in args.repo]

    has_venv = (ws / ".venv").exists() if args.no_venv else create_venv(ws)

    if ticket_file and (args.force or not (ws / "ticket.source.json").exists()):
        shutil.copyfile(ticket_file, ws / "ticket.source.json")

    # Workspace metadata: the single place hooks and skills read from.
    meta_path = ws / ".workspace.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    meta.setdefault("created", dt.date.today().isoformat())
    meta["ticket"] = ticket
    meta["profiles"] = sorted(set(meta.get("profiles", [])) | set(args.profile))
    meta["repos"] = sorted(set(meta.get("repos", [])) | set(repos))
    if repos and not args.clone:
        meta["branch"] = branch
    meta["ticket_source"] = "file" if (ws / "ticket.source.json").exists() else "jira-mcp"
    if has_venv:
        meta["venv"] = ".venv"
    meta["container_runtime"] = container_runtime()  # "docker", "podman" or null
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
    settings = {"files.exclude": {"**/.terraform": True}}
    if has_venv:
        settings["python.defaultInterpreterPath"] = "${workspaceFolder:" + ticket + "}/" + venv_python()
        settings["python.terminal.activateEnvironment"] = True
    code_ws = {"folders": folders, "settings": settings}
    write_if_absent(ws / f"{ticket}.code-workspace", json.dumps(code_ws, indent=2) + "\n", args.force)

    added = f" ({len(created)} missing template file(s) added)" if existed and created else ""
    log(f"{'updated' if existed else 'created'} {ws}{added}")
    log(f"python: {meta.get('venv', 'no .venv')} | containers: {meta.get('container_runtime') or 'none found'}")
    log(f"profiles: {', '.join(meta['profiles']) or 'none'} | brain: {meta.get('brain', 'not linked')} | repos: {', '.join(meta['repos']) or 'none'}")
    log(f"next: open {ticket}.code-workspace, start Claude Code and run /ticket")
    if not args.no_atlassian and meta["ticket_source"] == "jira-mcp":
        log("first time on this machine: run /mcp inside Claude Code to sign in to Atlassian")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

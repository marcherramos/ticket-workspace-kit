#!/usr/bin/env python3
"""Mechanical scorecard for the kit (layer A of docs/evaluation.md).

    python scripts/scorecard.py            # table + score, exit 1 if a critical check fails
    python scripts/scorecard.py --json

Deterministic, no model calls, a few seconds. It measures whether the kit is
well built, NOT whether it makes an agent work better: that is layer B.
Weights follow the OpenSSF Scorecard risk levels (critical 10, high 7.5,
medium 5, low 2.5). Each check is pass/fail; the score is the weighted share
of passed checks.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
CRITICAL, HIGH, MEDIUM, LOW = 10.0, 7.5, 5.0, 2.5
MAX_INSTRUCTION_LINES = 100
MAX_SESSION_START_LINES = 150
MAX_DESCRIPTION_CHARS = 1536

CHECKS = []


def check(check_id: str, weight: float, title: str):
    def register(func):
        CHECKS.append((check_id, weight, title, func))
        return func
    return register


def run(cmd: list[str], cwd: Path | None = None, stdin: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, input=stdin, capture_output=True, text=True, encoding="utf-8", timeout=120)


def front_matter(path: Path) -> dict[str, str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    data: dict[str, str] = {}
    if not lines or lines[0].strip() != "---":
        return data
    for line in lines[1:]:
        if line.strip() == "---":
            return data
        if ":" in line and not line.startswith((" ", "-")):
            key, value = line.split(":", 1)
            data[key.strip()] = value.strip()
    return {}


def tree_hash(folder: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        digest.update(path.relative_to(folder).as_posix().encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


class Sandbox:
    """One example workspace, created once and shared by the checks."""

    def __init__(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="twk-scorecard-"))
        self.brain = self.tmp / "brain"
        self.ws = self.tmp / "ws" / "PLAT-123"
        self.cmd = [PY, str(ROOT / "bin" / "new-workspace.py"), "PLAT-123", "--dest", str(self.tmp / "ws"),
                    "--brain", str(self.brain), "--init-brain", "--profile", "terraform", "--no-venv",
                    "--ticket-file", str(ROOT / "examples" / "tickets" / "PLAT-123.json")]
        self.first = run(self.cmd)

    def hook(self, script: str, payload: dict | None = None) -> subprocess.CompletedProcess:
        env_payload = json.dumps(payload) if payload is not None else ""
        return run([PY, str(self.ws / ".claude" / "hooks" / script)], cwd=self.ws, stdin=env_payload)

    def close(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)


@check("A1", CRITICAL, "Clean install into an empty directory")
def a1(sb: Sandbox) -> list[str]:
    problems = []
    if sb.first.returncode != 0:
        return [f"new-workspace.py exited {sb.first.returncode}: {sb.first.stderr.strip()[:300]}"]
    expected = ["CLAUDE.md", ".workspace.json", ".mcp.json", "PLAT-123.code-workspace", "ticket.source.json",
                "tasks/README.md", ".claude/settings.json", ".claude/settings.local.json",
                ".claude/agents/verifier.md", ".claude/skills/ticket/SKILL.md", ".claude/skills/task/SKILL.md",
                ".claude/skills/profile-terraform/SKILL.md", ".claude/profiles/terraform.json"]
    problems += [f"missing {rel}" for rel in expected if not (sb.ws / rel).is_file()]
    for rel in (".workspace.json", ".mcp.json", ".claude/settings.json", "PLAT-123.code-workspace"):
        try:
            json.loads((sb.ws / rel).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            problems.append(f"{rel} is not valid JSON ({exc})")
    return problems


@check("A2", HIGH, "Running the installer twice changes nothing")
def a2(sb: Sandbox) -> list[str]:
    before = tree_hash(sb.ws), tree_hash(sb.brain)
    second = run(sb.cmd)
    if second.returncode != 0:
        return [f"second run exited {second.returncode}"]
    after = tree_hash(sb.ws), tree_hash(sb.brain)
    return [] if before == after else ["files changed on the second run"]


@check("A3", CRITICAL, "Everything the instructions name exists")
def a3(sb: Sandbox) -> list[str]:
    problems = []
    skills = {p.parent.name for p in (sb.ws / ".claude" / "skills").glob("*/SKILL.md")}
    agents = {p.stem for p in (sb.ws / ".claude" / "agents").glob("*.md")}
    texts = [sb.ws / "CLAUDE.md", sb.ws / "tasks" / "README.md"]
    texts += list((sb.ws / ".claude").rglob("*.md"))
    for path in texts:
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(sb.ws).as_posix()
        for name in set(re.findall(r"(?<![\w/.])/([a-z][a-z-]+)`", text)):
            if name not in skills and name != "mcp":  # /mcp is a built-in command
                problems.append(f"{rel} names skill /{name}, which is not installed")
        for name in set(re.findall(r"`([a-z-]+)` agent", text)):
            if name not in agents:
                problems.append(f"{rel} names agent {name}, which is not installed")
    settings = json.loads((sb.ws / ".claude" / "settings.json").read_text(encoding="utf-8"))
    for groups in settings.get("hooks", {}).values():
        for group in groups:
            for hook in group.get("hooks", []):
                for script in re.findall(r"hooks/([\w.]+)", hook.get("command", "")) + \
                        re.findall(r"\s([\w]+\.py)\b", hook.get("command", "")):
                    if not (sb.ws / ".claude" / "hooks" / script).is_file():
                        problems.append(f"settings.json runs hooks/{script}, which does not exist")
    for path in (sb.ws / "CLAUDE.md",):
        for rel in re.findall(r"`((?:tasks|\.claude)/[\w./-]+\.\w+)`", path.read_text(encoding="utf-8")):
            if not (sb.ws / rel).exists():
                problems.append(f"CLAUDE.md points to {rel}, which does not exist")
    return problems


@check("A4", HIGH, "Always-loaded context stays within budget")
def a4(sb: Sandbox) -> list[str]:
    problems = []
    lines = len((sb.ws / "CLAUDE.md").read_text(encoding="utf-8").splitlines())
    if lines > MAX_INSTRUCTION_LINES:
        problems.append(f"CLAUDE.md has {lines} lines (budget {MAX_INSTRUCTION_LINES})")
    out = sb.hook("session_start.py").stdout.splitlines()
    if len(out) > MAX_SESSION_START_LINES:
        problems.append(f"session-start hook prints {len(out)} lines (budget {MAX_SESSION_START_LINES})")
    return problems


@check("A5", MEDIUM, "Skills have valid front matter")
def a5(sb: Sandbox) -> list[str]:
    problems = []
    sources = list((ROOT / "template" / ".claude" / "skills").glob("*/SKILL.md"))
    sources += list((ROOT / "profiles").glob("*/skill/SKILL.md"))
    for path in sources:
        fm = front_matter(path)
        rel = path.relative_to(ROOT).as_posix()
        if not fm.get("name") or not fm.get("description"):
            problems.append(f"{rel}: needs name and description")
            continue
        if len(fm["description"]) > MAX_DESCRIPTION_CHARS:
            problems.append(f"{rel}: description is {len(fm['description'])} chars (max {MAX_DESCRIPTION_CHARS})")
        if "Use " not in fm["description"]:
            problems.append(f"{rel}: description does not say when to use the skill")
    return problems


@check("A6", HIGH, "Agents declare their tools and their limits")
def a6(sb: Sandbox) -> list[str]:
    problems = []
    for path in (ROOT / "template" / ".claude" / "agents").glob("*.md"):
        fm = front_matter(path)
        text = path.read_text(encoding="utf-8")
        if not fm.get("tools"):
            problems.append(f"{path.name}: no explicit tools list (it would inherit every tool)")
        if "## Limits" not in text:
            problems.append(f"{path.name}: no 'Limits' section")
        if path.stem == "verifier" and re.search(r"\b(Edit|Write)\b", fm.get("tools", "")):
            problems.append("verifier can edit files; it must be read-only")
    return problems


@check("A7", HIGH, "Hooks run, exit 0 and decide correctly")
def a7(sb: Sandbox) -> list[str]:
    problems = []
    start = sb.hook("session_start.py")
    if start.returncode != 0 or "PLAT-123" not in start.stdout:
        problems.append("session_start.py did not print the ticket")
    must_ask = ["terraform apply -auto-approve", "terraform -chdir=envs/prod destroy", "kubectl -n prod delete pod x",
                "kubectl apply -f deploy.yaml", "helm upgrade --install api ./chart", "git push --force origin main",
                "terraform state rm aws_s3_bucket.state", "docker push registry.example.com/api:1",
                "ansible-playbook -i prod site.yml"]
    must_pass = ["terraform plan -out=tfplan", "terraform validate", "kubectl get pods -A", "helm template ./chart",
                 "git push origin feature/x", "kubectl apply --dry-run=client -f x.yaml | cat",
                 "docker build -t api:dev .", "ansible-playbook -i prod site.yml --check"]
    for command in must_ask:
        out = sb.hook("guard.py", {"tool_name": "Bash", "tool_input": {"command": command}})
        if out.returncode != 0 or '"ask"' not in out.stdout:
            problems.append(f"guard did not ask before: {command}")
    for command in must_pass:
        out = sb.hook("guard.py", {"tool_name": "Bash", "tool_input": {"command": command}})
        if out.returncode != 0 or out.stdout.strip():
            problems.append(f"guard interfered with a safe command: {command}")
    for name in ("executeWrite", "executeDestructive", "addCommentToJiraIssue", "manageJiraSprint"):
        out = sb.hook("guard.py", {"tool_name": f"mcp__atlassian__{name}", "tool_input": {}})
        if '"ask"' not in out.stdout:
            problems.append(f"guard did not ask before Atlassian tool {name}")
    for name in ("getJiraIssue", "listJiraIssueComments", "search", "executeRead"):
        out = sb.hook("guard.py", {"tool_name": f"mcp__atlassian__{name}", "tool_input": {}})
        if out.stdout.strip():
            problems.append(f"guard interfered with Atlassian read {name}")
    edited = sb.ws / "scratch" / "note.txt"
    edited.write_text("x", encoding="utf-8")
    val = sb.hook("validate.py", {"tool_name": "Write", "tool_input": {"file_path": str(edited)}})
    if val.returncode != 0:
        problems.append("validate.py failed on a file no validator applies to")
    for script in ("guard.py", "validate.py"):
        if sb.hook(script, None).returncode != 0:
            problems.append(f"{script} crashed on empty input")
    return problems


@check("A8", CRITICAL, "MCP configuration carries no credentials")
def a8(sb: Sandbox) -> list[str]:
    problems = []
    text = (sb.ws / ".mcp.json").read_text(encoding="utf-8")
    if re.search(r"(?i)(token|authorization|bearer|password|secret|api[_-]?key)", text):
        problems.append(".mcp.json contains a credential-looking key")
    for server, conf in json.loads(text).get("mcpServers", {}).items():
        if "url" in conf and not conf["url"].startswith("https://"):
            problems.append(f"MCP server {server} is not https")
        if "env" in conf or "headers" in conf:
            problems.append(f"MCP server {server} embeds env or headers")
    return problems


@check("A9", MEDIUM, "Scripts are syntactically valid")
def a9(sb: Sandbox) -> list[str]:
    problems = []
    for path in ROOT.rglob("*.py"):
        if ".git" in path.parts:
            continue
        try:
            compile(path.read_text(encoding="utf-8"), str(path), "exec")
        except SyntaxError as exc:
            problems.append(f"{path.relative_to(ROOT).as_posix()}: line {exc.lineno}: {exc.msg}")
    shell = shutil.which("sh")
    for path in ROOT.rglob("*.sh"):
        if shell and run([shell, "-n", str(path)]).returncode != 0:
            problems.append(f"{path.relative_to(ROOT).as_posix()}: shell syntax error")
    return problems


@check("A10", MEDIUM, "Profiles are complete")
def a10(sb: Sandbox) -> list[str]:
    problems = []
    profiles = [p for p in (ROOT / "profiles").iterdir() if p.is_dir()]
    if not profiles:
        return ["no profiles"]
    for profile in profiles:
        try:
            conf = json.loads((profile / "profile.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            problems.append(f"{profile.name}: profile.json missing or invalid")
            continue
        if not conf.get("validators"):
            problems.append(f"{profile.name}: no validators")
        for validator in conf.get("validators", []):
            selects = validator.get("glob") or validator.get("path_glob")
            if not selects or not validator.get("command"):
                problems.append(f"{profile.name}: validator without glob/path_glob or command")
        if not conf.get("tools"):
            problems.append(f"{profile.name}: no tools list")
        if not (profile / "skill" / "SKILL.md").is_file():
            problems.append(f"{profile.name}: no skill")
    return problems


@check("A11", MEDIUM, "The brain template is self-describing")
def a11(sb: Sandbox) -> list[str]:
    out = run([PY, str(ROOT / "brain-template" / "_tools" / "brain_lint.py"), str(sb.brain)])
    return [] if out.returncode == 0 else [line for line in out.stdout.splitlines() if line.startswith("ERROR")][:5]


@check("A12", CRITICAL, "No secrets or private data in the repository")
def a12(sb: Sandbox) -> list[str]:
    patterns = {
        "token": r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,})",
        "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
        "email": r"[A-Za-z0-9._%+-]+@(?!example\.(?:com|org)\b|users\.noreply\.github\.com\b)[A-Za-z0-9.-]+\.[a-z]{2,}",
        "local path": r"(?i)([a-z]:[\\/]+users[\\/]+\w+|/home/\w+/|/Users/\w+/)",
    }
    # Optional local denylist (one term per line), never committed: names that must not leak.
    deny = os.environ.get("TWK_DENYLIST")
    if deny and Path(deny).is_file():
        terms = [t.strip() for t in Path(deny).read_text(encoding="utf-8").splitlines() if t.strip()]
        if terms:
            patterns["denylisted term"] = "(?i)(" + "|".join(re.escape(t) for t in terms) + ")"
    tracked = run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=ROOT)
    files = [ROOT / f for f in tracked.stdout.splitlines()] if tracked.returncode == 0 else list(ROOT.rglob("*"))
    problems = []
    for path in files:
        if not path.is_file() or ".git" in path.parts:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for label, pattern in patterns.items():
            if path.name == "scorecard.py" and label != "denylisted term":
                continue  # this file holds the patterns themselves
            match = re.search(pattern, text)
            if match:
                problems.append(f"{path.relative_to(ROOT).as_posix()}: {label}")
    return problems


@check("A13", LOW, "Repository hygiene")
def a13(sb: Sandbox) -> list[str]:
    needed = ["README.md", "LICENSE", "CHANGELOG.md", "CONTRIBUTING.md", ".github/workflows/ci.yml",
              "docs/architecture.md", "docs/evaluation.md"]
    return [f"missing {rel}" for rel in needed if not (ROOT / rel).is_file()]


def main() -> int:
    parser = argparse.ArgumentParser(description="Mechanical scorecard for ticket-workspace-kit.")
    parser.add_argument("--json", action="store_true", help="Machine-readable output")
    parser.add_argument("--min-score", type=float, default=0.0,
                        help="Also exit 1 when the score is below this value (CI uses 100)")
    args = parser.parse_args()

    sandbox = Sandbox()
    results = []
    try:
        for check_id, weight, title, func in CHECKS:
            try:
                problems = func(sandbox)
            except Exception as exc:  # a crashing check is a failed check
                problems = [f"check crashed: {exc!r}"]
            results.append({"id": check_id, "weight": weight, "title": title,
                            "passed": not problems, "problems": problems})
    finally:
        sandbox.close()

    total = sum(r["weight"] for r in results)
    earned = sum(r["weight"] for r in results if r["passed"])
    score = round(100 * earned / total, 1)
    critical_failed = [r["id"] for r in results if not r["passed"] and r["weight"] == CRITICAL]

    if args.json:
        print(json.dumps({"score": score, "checks": results}, indent=2))
    else:
        print("| Check | Weight | Result | What it verifies |")
        print("|---|---|---|---|")
        for r in results:
            print(f"| {r['id']} | {r['weight']:g} | {'PASS' if r['passed'] else 'FAIL'} | {r['title']} |")
        for r in results:
            for problem in r["problems"]:
                print(f"  - {r['id']}: {problem}")
        print(f"\nMechanical score: {score}/100 ({sum(r['passed'] for r in results)}/{len(results)} checks)")
        print("This score says the kit is well formed. It does not say it makes an agent better: see docs/evaluation.md.")
    return 1 if critical_failed or score < args.min_score else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())

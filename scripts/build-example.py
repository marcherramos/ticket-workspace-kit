#!/usr/bin/env python3
"""Regenerate the kit-owned files of examples/workspace/PLAT-123.

    python scripts/build-example.py           # rewrite the example
    python scripts/build-example.py --check   # exit 1 if the example is out of date

The example is a real workspace: the installer writes the scaffold, and an
agent session wrote ticket.md and the task files. This script only touches
the scaffold, so the example always shows what the current installer
produces. The files written by the agent are kept as they were recorded.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "examples" / "workspace" / "PLAT-123"
BRAIN_PLACEHOLDER = "/path/to/brain"
# Written by the agent during the recorded session, never regenerated.
AGENT_FILES = {"ticket.md"}
# Machine-specific or empty working folders: explained in examples/README.md, not committed.
SKIP = {".claude/settings.local.json", "scratch/.gitkeep"}


def generate(tmp: Path) -> dict[str, str]:
    brain = tmp / "brain"
    cmd = [sys.executable, str(ROOT / "bin" / "new-workspace.py"), "PLAT-123", "--dest", str(tmp / "ws"),
           "--brain", str(brain), "--init-brain", "--profile", "terraform",
           "--ticket-file", str(ROOT / "examples" / "tickets" / "PLAT-123.json")]
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if result.returncode != 0:
        sys.exit(result.stderr)
    ws = tmp / "ws" / "PLAT-123"
    files = {}
    for path in sorted(p for p in ws.rglob("*") if p.is_file()):
        rel = path.relative_to(ws).as_posix()
        if rel in SKIP or rel.startswith(".venv/"):
            continue
        text = path.read_text(encoding="utf-8").replace(brain.resolve().as_posix(), BRAIN_PLACEHOLDER)
        if rel == ".workspace.json":  # the creation date is the day the example was recorded
            text = re.sub(r'"created": "[0-9-]+"', '"created": "2026-12-01"', text)
        if rel == ".workspace.json":  # recorded on a machine with Docker
            data = json.loads(text)
            data["container_runtime"] = "docker"
            text = json.dumps(data, indent=2) + "\n"
        text = text.replace(".venv/Scripts/python.exe", ".venv/bin/python")
        files[rel] = text
    return files


def is_agent_file(rel: str) -> bool:
    return rel in AGENT_FILES or (rel.startswith("tasks/T") and rel.endswith(".md"))


def main() -> int:
    parser = argparse.ArgumentParser(description="Regenerate or check the example workspace.")
    parser.add_argument("--check", action="store_true", help="Only report differences")
    args = parser.parse_args()

    tmp = Path(tempfile.mkdtemp(prefix="twk-example-"))
    try:
        expected = generate(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    committed = {p.relative_to(EXAMPLE).as_posix() for p in EXAMPLE.rglob("*") if p.is_file()} if EXAMPLE.exists() else set()
    problems = []
    for rel, text in expected.items():
        target = EXAMPLE / rel
        current = target.read_text(encoding="utf-8") if target.is_file() else None
        if current == text:
            continue
        if args.check:
            problems.append(f"{rel}: {'missing' if current is None else 'differs from what the installer produces'}")
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8", newline="\n")
            print(f"wrote {rel}")
    for rel in sorted(committed - set(expected)):
        if not is_agent_file(rel):
            problems.append(f"{rel}: not produced by the installer and not a recorded agent file")

    for line in problems:
        print(f"OUT OF DATE {line}")
    if problems and args.check:
        print("Run: python scripts/build-example.py")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())

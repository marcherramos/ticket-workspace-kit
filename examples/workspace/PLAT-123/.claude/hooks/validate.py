#!/usr/bin/env python3
"""PostToolUse hook: run the profile's validator on the file that was just edited.

Validators come from .claude/profiles/*.json. A validator whose tool is not
installed is skipped silently: the hook reports problems, it never invents
them. Exit code 2 sends stderr back to the agent so it can fix the file.
"""
from __future__ import annotations

import fnmatch
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TIMEOUT_SECONDS = 60


def matches(target: Path, validator: dict) -> bool:
    """`glob` matches the file name; `path_glob` matches the whole path (posix style)."""
    if "path_glob" in validator:
        path = target.resolve().as_posix()
        return any(fnmatch.fnmatch(path, pattern) for pattern in validator["path_glob"])
    return fnmatch.fnmatch(target.name, validator.get("glob", ""))


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    file_path = (event.get("tool_input") or {}).get("file_path")
    if not file_path:
        return 0
    target = Path(file_path)
    if not target.is_file():
        return 0

    failures = []
    for profile in sorted((ROOT / ".claude" / "profiles").glob("*.json")):
        try:
            validators = json.loads(profile.read_text(encoding="utf-8")).get("validators", [])
        except (OSError, ValueError):
            continue
        for validator in validators:
            if not matches(target, validator):
                continue
            command = [
                part.replace("{file}", str(target)).replace("{dir}", str(target.parent))
                for part in validator.get("command", [])
            ]
            if not command or shutil.which(command[0]) is None:
                continue
            name = validator.get("name", command[0])
            try:
                result = subprocess.run(command, capture_output=True, text=True, timeout=TIMEOUT_SECONDS)
            except (OSError, subprocess.TimeoutExpired) as exc:
                failures.append(f"{name}: could not run ({exc})")
                continue
            if result.returncode != 0:
                output = (result.stdout + result.stderr).strip()[-2000:]
                failures.append(f"{name} failed on {target.name}:\n{output}")

    if failures:
        print("\n\n".join(failures), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

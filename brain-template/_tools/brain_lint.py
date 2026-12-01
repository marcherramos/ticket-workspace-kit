#!/usr/bin/env python3
"""Keep the brain self-describing.

    python _tools/brain_lint.py            # check, exit 1 on problems
    python _tools/brain_lint.py --fix      # rebuild the generated index blocks

What it enforces:
  * every note has front matter with title, type, summary, updated and status
  * every folder with notes has an index.md whose generated block lists them
  * the root index.md lists every section with its description
  * relative links between notes point to files that exist
  * notes not updated for a long time are reported (warning, not an error)

Standard library only. Folders starting with "_" or "." are ignored.
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

REQUIRED = ("title", "type", "summary", "updated", "status")
STATUSES = {"current", "stale", "superseded"}
BEGIN, END = "<!-- BEGIN GENERATED INDEX -->", "<!-- END GENERATED INDEX -->"
ROOT_FILES = {"AGENTS.md", "CLAUDE.md", "index.md", "log.md", "README.md"}
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)#\s]+)(?:#[^)]*)?\)")
STALE_DAYS = 365


def front_matter(path: Path) -> dict[str, str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    data: dict[str, str] = {}
    if not lines or lines[0].strip() != "---":
        return data
    for line in lines[1:]:
        if line.strip() == "---":
            return data
        if ":" in line:
            key, value = line.split(":", 1)
            data[key.strip()] = value.strip().strip('"')
    return {}


def sections(brain: Path) -> list[Path]:
    return sorted(p for p in brain.iterdir() if p.is_dir() and not p.name.startswith(("_", ".")))


def notes_in(folder: Path) -> list[Path]:
    return sorted(p for p in folder.glob("*.md") if p.name != "index.md")


def generated_block(lines: list[str]) -> str:
    body = "\n".join(lines) if lines else "_Nothing here yet._"
    return f"{BEGIN}\n{body}\n{END}"


def replace_block(text: str, block: str) -> str:
    if BEGIN in text and END in text:
        return re.sub(re.escape(BEGIN) + r".*?" + re.escape(END), lambda _: block, text, flags=re.S)
    return text.rstrip("\n") + "\n\n" + block + "\n"


def expected_section_block(folder: Path) -> str:
    lines = []
    for note in notes_in(folder):
        fm = front_matter(note)
        status = "" if fm.get("status", "current") == "current" else f" _({fm.get('status')})_"
        lines.append(f"- [{fm.get('title', note.stem)}]({note.name}): {fm.get('summary', 'NO SUMMARY')}{status}")
    for sub in sections(folder):
        desc = front_matter(sub / "index.md").get("description", "NO DESCRIPTION") if (sub / "index.md").exists() else "NO INDEX"
        lines.append(f"- [{sub.name}/]({sub.name}/index.md): {desc}")
    return generated_block(lines)


def expected_root_block(brain: Path) -> str:
    lines = []
    for folder in sections(brain):
        index = folder / "index.md"
        desc = front_matter(index).get("description", "NO DESCRIPTION") if index.exists() else "NO INDEX"
        lines.append(f"- [{folder.name}/]({folder.name}/index.md): {desc}")
    return generated_block(lines)


def current_block(text: str) -> str | None:
    match = re.search(re.escape(BEGIN) + r".*?" + re.escape(END), text, flags=re.S)
    return match.group(0) if match else None


def all_folders(brain: Path) -> list[Path]:
    found = []
    stack = sections(brain)
    while stack:
        folder = stack.pop()
        found.append(folder)
        stack.extend(sections(folder))
    return sorted(found)


def lint(brain: Path, fix: bool) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    today = dt.date.today()

    for name in ("AGENTS.md", "index.md", "log.md"):
        if not (brain / name).is_file():
            errors.append(f"{name}: missing at the brain root")

    for folder in all_folders(brain):
        rel = folder.relative_to(brain).as_posix()
        index = folder / "index.md"
        if not index.exists():
            if fix:
                index.write_text(
                    f"---\ndescription: TODO describe what belongs in {rel}/\n---\n\n# {folder.name}\n\n"
                    + expected_section_block(folder) + "\n", encoding="utf-8", newline="\n")
                warnings.append(f"{rel}/index.md: created, add a description")
            else:
                errors.append(f"{rel}/index.md: missing (run with --fix)")
        if index.exists():
            text = index.read_text(encoding="utf-8")
            description = front_matter(index).get("description", "")
            if not description or description.startswith("TODO"):
                errors.append(f"{rel}/index.md: front matter needs a real 'description'")
            expected = expected_section_block(folder)
            if current_block(text) != expected:
                if fix:
                    index.write_text(replace_block(text, expected), encoding="utf-8", newline="\n")
                else:
                    errors.append(f"{rel}/index.md: generated index is out of date (run with --fix)")

        for note in notes_in(folder):
            note_rel = note.relative_to(brain).as_posix()
            fm = front_matter(note)
            missing = [key for key in REQUIRED if not fm.get(key)]
            if missing:
                errors.append(f"{note_rel}: front matter missing {', '.join(missing)}")
                continue
            if fm["status"] not in STATUSES:
                errors.append(f"{note_rel}: status must be one of {', '.join(sorted(STATUSES))}")
            try:
                age = (today - dt.date.fromisoformat(fm["updated"])).days
                if age > STALE_DAYS and fm["status"] == "current":
                    warnings.append(f"{note_rel}: not updated for {age} days but still marked current")
            except ValueError:
                errors.append(f"{note_rel}: 'updated' must be YYYY-MM-DD")

    root_index = brain / "index.md"
    if root_index.is_file():
        text = root_index.read_text(encoding="utf-8")
        expected = expected_root_block(brain)
        if current_block(text) != expected:
            if fix:
                root_index.write_text(replace_block(text, expected), encoding="utf-8", newline="\n")
            else:
                errors.append("index.md: generated index is out of date (run with --fix)")

    for path in sorted(brain.rglob("*.md")):
        if any(part.startswith(("_", ".")) for part in path.relative_to(brain).parts):
            continue
        for target in LINK_RE.findall(path.read_text(encoding="utf-8")):
            if re.match(r"^[a-z][a-z0-9+.-]*:", target):  # http:, mailto:, etc.
                continue
            if not (path.parent / target).exists():
                errors.append(f"{path.relative_to(brain).as_posix()}: broken link to {target}")

    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="Check or repair the indexes of a second brain.")
    parser.add_argument("brain", nargs="?", default=str(Path(__file__).resolve().parents[1]),
                        help="Brain root (default: the folder this script lives in)")
    parser.add_argument("--fix", action="store_true", help="Rebuild generated index blocks")
    args = parser.parse_args()
    brain = Path(args.brain).expanduser().resolve()
    if not brain.is_dir():
        print(f"{brain} is not a folder", file=sys.stderr)
        return 2
    errors, warnings = lint(brain, args.fix)
    if args.fix:  # report the state after fixing
        errors, more = lint(brain, False)
        warnings = sorted(set(warnings + more))
    for line in warnings:
        print(f"WARN  {line}")
    for line in errors:
        print(f"ERROR {line}")
    print(f"{len(errors)} error(s), {len(warnings)} warning(s) in {brain}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())

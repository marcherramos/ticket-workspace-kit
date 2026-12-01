# How this brain works

This folder is a shared knowledge base that agents and people both read and
write. **You do not need to know its layout in advance: this file and the
indexes tell you.** Read this file, then `index.md`, then follow links.

## Reading

1. Start at `index.md`. It lists every section and what belongs in it.
2. Open the `index.md` of the section you need. It lists every note with a
   one-line summary.
3. Open only the notes whose summary matches the question. Do not read the
   whole brain.
4. `log.md` shows what changed most recently, newest at the bottom.
5. A note marked `stale` or `superseded` is history, not guidance. If it is
   the only thing you found, say so.

## Writing

Every note is a Markdown file that starts with this front matter:

```markdown
---
title: Short, specific title
type: runbook | decision | system | ticket | tool | note
summary: One line that lets a reader decide whether to open the note
updated: YYYY-MM-DD
status: current | stale | superseded
ticket: PLAT-123        # optional: where this knowledge came from
---
```

Rules:

- **Put the note in the section whose `index.md` description fits it.** If no
  section fits, create a new folder with its own `index.md` (front matter
  `description:` plus a title). New sections are welcome; orphan notes are not.
- **One subject per note.** Update the existing note instead of writing a
  second one about the same thing; bump `updated`.
- **When a note replaces another**, set the old one to `superseded` and link
  to the new one from its first line.
- **Link with relative paths** so the links work for everyone.
- **Append one line to `log.md`** for every note you add or change:
  `## [YYYY-MM-DD] added|updated|superseded | path/to/note.md | TICKET`
- **Run `python _tools/brain_lint.py --fix`** after writing. It rebuilds the
  generated part of every index and fails if a note has no front matter or a
  link is broken. Never edit the text between the `GENERATED INDEX` markers by
  hand.

## What never goes in here

- Secrets, tokens, passwords, private keys. Write where the secret lives and
  how to request access, never its value.
- Personal data about colleagues or customers.
- Raw dumps (full logs, full exports). Summarise and link to the source.

## What is worth writing

Write what the next engineer would otherwise have to rediscover: why a
decision was taken, how a system really behaves, the steps of an operation
that worked, which portal grants what. If it is in the code or the ticket and
easy to find there, link to it instead of copying it.

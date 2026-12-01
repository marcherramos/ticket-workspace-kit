#!/bin/sh
# Runs a hook script with whichever Python 3 is on PATH.
# A missing interpreter must never block the session: exit 0 with a note.
dir=$(dirname "$0")
for py in python3 python; do
  if command -v "$py" >/dev/null 2>&1 && "$py" -c "import sys; sys.exit(0 if sys.version_info[0] == 3 else 1)" 2>/dev/null; then
    exec "$py" "$dir/$1"
  fi
done
echo "ticket-workspace-kit: Python 3 not found, hook $1 skipped" >&2
exit 0

#!/bin/bash
# Inject brain index at session start so the agent knows what knowledge is available.

set -eu

BRAIN_DIR="${CLAUDE_PROJECT_DIR}/brain"
# Skip linked vaults. find ignores symlinks and requires a single hard link.
[[ -d "$BRAIN_DIR" && ! -L "$BRAIN_DIR" ]] || exit 0
cd "$BRAIN_DIR"
[[ -n $(find index.md -prune -type f -links 1 -print 2>/dev/null) ]] || exit 0

echo "Brain vault index — read the relevant files before acting:"
echo ""
cat index.md

#!/bin/bash
# auto-index-brain.sh — PostToolUse hook
# Regenerates brain/index.md when brain/ files are added or removed.
# Emits bare wikilinks — no LLM-generated descriptions.

# Consume hook input
cat > /dev/null

set -euo pipefail

BRAIN_DIR="${CLAUDE_PROJECT_DIR}/brain"
INDEX="${BRAIN_DIR}/index.md"

[ -d "$BRAIN_DIR" ] || exit 0
[ -f "$INDEX" ] || exit 0

# Only the root index excludes itself. Keep entrypoints like [[plans/index]].
disk=$(cd "$BRAIN_DIR" && find . -name "*.md" ! -path "./index.md" -type f \
    | sed 's|^\./||; s|\.md$||' \
    | sort)

# Wikilinks in current index
indexed=$(sed -n 's/.*\[\[\([^]]*\)\]\].*/\1/p' "$INDEX" | sort)

# Exit fast if nothing changed (no new/removed files)
[ "$disk" = "$indexed" ] && exit 0

# --- Drift detected, rebuild ---

# Emit a list of bare wikilinks
emit_files() {
    while IFS= read -r f; do
        [ -z "$f" ] && continue
        echo "- [[$f]]"
    done
}

# Collect all top-level directories
dirs=$(printf '%s\n' "$disk" | sed -n 's|/.*||p' | sort -u)

# Rebuild index
{
    echo "# Brain"
    while IFS= read -r section; do
        [ -n "$section" ] || continue
        header=$(printf '%s\n' "$section" | awk '{print toupper(substr($0,1,1)) substr($0,2)}')
        printf '\n## %s\n' "$header"
        printf '%s\n' "$disk" | awk -F/ -v dir="$section" '$1 == dir' | emit_files
    done <<< "$dirs"

    # A note like principles.md is already listed under its matching directory.
    standalone=$(printf '%s\n' "$disk" | grep -v '/' | grep -Fvx -e "$dirs" || true)
    if [ -n "$standalone" ]; then
        printf '\n## Other\n'
        echo "$standalone" | emit_files
    fi
} > "$INDEX"

#!/bin/bash
# auto-index-brain.sh — PostToolUse hook
# Regenerates brain/index.md when brain/ files are added or removed.
# Emits bare wikilinks — no LLM-generated descriptions.

# Consume hook input
cat > /dev/null

set -euo pipefail

BRAIN_DIR="${CLAUDE_PROJECT_DIR}/brain"
INDEX=index.md

# Skip linked vaults. find ignores symlinks and requires a single hard link.
[[ -d "$BRAIN_DIR" && ! -L "$BRAIN_DIR" ]] || exit 0
cd "$BRAIN_DIR"
[[ -n $(find "$INDEX" -prune -type f -links 1 -print 2>/dev/null) ]] || exit 0

# Only the root index excludes itself. Keep entrypoints like [[plans/index]].
disk=$(find . -name "*.md" ! -path "./index.md" -type f \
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

# Preserve permissions and replace the index only after a successful rebuild.
tmp=$(mktemp ./.index.XXXXXXXX)
trap 'rm -f "$tmp"' EXIT
cp -p "$INDEX" "$tmp"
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
} > "$tmp"
mv -f "$tmp" "$INDEX"

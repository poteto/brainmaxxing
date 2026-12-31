#!/bin/sh
set -eu
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
echo keep > "$tmp/out.md"
if sh .agents/skills/meditate/scripts/snapshot.sh "$tmp/missing" "$tmp/out.md" 2>/dev/null; then
  echo "expected failure for missing directory" >&2
  exit 1
fi
grep -qx keep "$tmp/out.md"
mkdir "$tmp/brain"
echo hello > "$tmp/brain/note.md"
sh .agents/skills/meditate/scripts/snapshot.sh "$tmp/brain" "$tmp/out.md" >/dev/null
grep -q hello "$tmp/out.md"
echo ok

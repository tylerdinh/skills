#!/usr/bin/env bash
# Link every skill in this repo into ~/.claude/skills.
# Only adds links: it never overwrites or deletes anything.
set -euo pipefail

repo="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
dest="$HOME/.claude/skills"
mkdir -p "$dest"

for dir in "$repo"/skills/*/; do
  dir="${dir%/}"
  name="$(basename "$dir")"
  target="$dest/$name"
  if [ -L "$target" ] && [ "$(readlink "$target")" = "$dir" ]; then
    continue
  fi
  if [ -e "$target" ] || [ -L "$target" ]; then
    echo "SKIPPED $name: $target already exists" >&2
    continue
  fi
  ln -s "$dir" "$target"
  echo "linked $name"
done

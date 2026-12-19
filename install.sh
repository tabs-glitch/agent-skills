#!/usr/bin/env bash
# Link these skills into every agent found on this machine. Existing skills are never replaced.
#   ./install.sh                 all skills
#   ./install.sh team-usa        only the named ones
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
[ $# -gt 0 ] || set -- $(ls "$here/skills")
case " $* " in *" council "*) ;; *" bench "*) set -- "$@" council ;; esac  # bench uses council
for home in "$HOME/.claude" "$HOME/.codex" "$HOME/.grok" "$HOME/.cursor"; do
  [ -d "$home" ] || continue
  mkdir -p "$home/skills"
  for name in "$@"; do
    [ -f "$here/skills/$name/SKILL.md" ] || { echo "no such skill: $name" >&2; exit 1; }
    target="$home/skills/$name"
    if [ -e "$target" ] || [ -L "$target" ]; then echo "skip    $target (already exists)"
    else ln -s "$here/skills/$name" "$target"; echo "linked  $target"; fi
  done
done

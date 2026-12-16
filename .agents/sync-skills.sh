#!/usr/bin/env bash
# Mirror .agents/skills/<name> into .claude/skills/<name> for Claude Code.
# Codex and Antigravity read .agents/skills directly; Claude Code reads only .claude/skills.
# Usage: .agents/sync-skills.sh [--copy] [--check]
#   --copy   copy instead of symlink (Windows without symlink rights); re-run after edits
#   --check  report what would change and exit 1 if anything is out of sync; writes nothing
# A real folder in .claude/skills (a Claude-only skill) is never touched. Copies made by --copy carry a
# marker file, so later runs can tell them apart from Claude-only folders and remove them when the skill goes.
# A plain file there is replaced: without symlink rights, Git checks a symlink out as a small text file.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
src="$root/.agents/skills"
dst="$root/.claude/skills"
marker=".copied-from-agents-skills"
mode="link"; check=0
for a in "$@"; do
  case "$a" in
    --copy) mode="copy" ;;
    --check) check=1 ;;
    *) echo "unknown option: $a" >&2; exit 2 ;;
  esac
done
[ $check -eq 1 ] || mkdir -p "$dst"
changed=0
# The new link or copy is made here first, so a failure never leaves a skill missing. One command per line:
# `set -e` ignores a failure inside an && chain.
new="$dst/.sync-skills.$$"
trap 'rm -rf "$new"' EXIT
for dir in "$src"/*/; do
  [ -f "$dir/SKILL.md" ] || continue
  name="$(basename "$dir")"
  target="$dst/$name"
  if [ -d "$target" ] && [ ! -L "$target" ] && [ ! -f "$target/$marker" ]; then
    echo "skip $name: .claude/skills/$name is a real folder (a Claude-only skill?); move it to .agents/skills to share it" >&2
    continue
  fi
  if [ "$mode" = "link" ]; then
    want="../../.agents/skills/$name"
    if [ -L "$target" ] && [ "$(readlink "$target")" = "$want" ]; then continue; fi
    changed=1
    if [ $check -eq 1 ]; then echo "would link $name"; continue; fi
    ln -s "$want" "$new"
    [ -L "$new" ] || { echo "can't create symlinks here; run with --copy" >&2; exit 1; }
    rm -rf "$target"
    mv "$new" "$target"
    echo "linked $name"
  else
    if [ ! -L "$target" ] && [ -f "$target/$marker" ] && diff -rq -x "$marker" "${dir%/}" "$target" >/dev/null 2>&1; then continue; fi
    changed=1
    if [ $check -eq 1 ]; then echo "would copy $name"; continue; fi
    cp -R "${dir%/}" "$new"
    touch "$new/$marker"
    rm -rf "$target"
    mv "$new" "$target"
    echo "copied $name"
  fi
done
# remove links into .agents/skills whose target is gone, and copies of skills deleted from .agents/skills
for entry in "$dst"/*; do
  [ -e "$entry" ] || [ -L "$entry" ] || continue
  name="$(basename "$entry")"
  stale=0
  if [ -L "$entry" ]; then
    case "$(readlink "$entry")" in ../../.agents/skills/*) [ -e "$entry" ] || stale=1 ;; esac
  elif [ -f "$entry/$marker" ] && [ ! -f "$src/$name/SKILL.md" ]; then
    stale=1
  fi
  [ $stale -eq 1 ] || continue
  changed=1
  if [ $check -eq 1 ]; then echo "would remove stale $name"; continue; fi
  rm -rf "$entry"
  echo "removed stale $name"
done
if [ $check -eq 1 ] && [ $changed -eq 1 ]; then exit 1; fi
exit 0

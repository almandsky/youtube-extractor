---
name: agent-setup
description: Where agent instructions, memory and skills live in this repo, which agents read what, and how the setup is maintained
type: reference
status: active
updated: 2026-12-14
evidence: created by the project-init skill on 2026-12-14
---

- `AGENTS.md` is the one source of instructions. Claude Code, Codex and Antigravity load it by themselves. `CLAUDE.md` and `GEMINI.md` only import it and add notes specific to that tool.
- Skills: the canonical copy is in `.agents/skills/` (read by Codex and Antigravity). `.claude/skills/` holds symlinks for Claude Code, which does not read `.agents/skills/`. `.agents/sync-skills.sh` keeps the symlinks in step.
- Memory: `MEMORY.md` (index), `memory/topics/` (durable facts), `memory/log/` (raw session notes), `memory/ledger.md` (instruction changes and their outcomes). Format and upkeep: `memory/README.md`.
- `.agents/check_memory.py` reports when memory is over budget, has topics with broken frontmatter, or has `feedback` topics without an "Applies when" line.
- Rules in `AGENTS.md` end with what enforces them. A correction that could recur becomes a check before it becomes prose ("Corrections" in `memory/README.md`).

**Why:** one canonical file per concern keeps every agent on the same instructions, and lets Claude-only or Codex-only setups drift less.
**How to apply:** change instructions in `AGENTS.md`, never in a per-tool copy. If the `learning-loop` skill is installed on your machine (it comes from project-initializer, not from this repo), run it from time to time to audit the setup against how agents actually behave here; if it isn't, skip that step.

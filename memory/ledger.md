# Instruction ledger

Last review: never

Each change to `AGENTS.md`, `CLAUDE.md`, a skill, or the memory protocol, with the problem it addressed and whether it worked.
Write the prediction **before** you see the result, and fill in the outcome after a few sessions. Keep rejected attempts, so nobody tries them again.

Outcomes: `pending` · `kept` (it fixed what it predicted) · `narrowed` (kept, with a condition) · `rejected` (made things worse or did nothing; say what) · `not evaluated` (never got a fair test; say why).

## L-001 · 2026-12-14 · initial agent setup
- **Problem:** a new, empty, public repo. Nothing yet told agents what it is for, what is known about fetching transcripts, or what must never be committed.
- **Change:** project-init scaffold: `AGENTS.md` (the purpose; rules for a public repo, transcript timestamps and no live calls in tests), `CLAUDE.md`/`GEMINI.md` imports, `MEMORY.md` with the `fetching-transcripts` topic seeded from knowledge-graph-system, `docs/decisions.md` (D-001, D-002, Q-1, Q-2), and `.gitignore` lines for `memory/MEMORY_*.md` and `.env`.
- **Predicts:** (1) agents read `MEMORY.md` at start, and read `fetching-transcripts` before writing fetch code; (2) the first fetch code uses `.fetch()` on an instance and keeps segment times; (3) no secret, `.env` or `memory/MEMORY_*.md` file is ever committed; (4) tests run offline; (5) Map and Commands get filled as code lands. Check with the `learning-loop` skill, if it is installed on your machine, or by reading the first PRs.
- **Models:** claude-opus-5-5 wrote it; written for Claude Code, Codex and Antigravity.
- **Outcome:** pending

<!-- Template for an entry; copy it above the line, newest first.

## L-001 · YYYY-MM-DD · AGENTS.md > Rules
- **Problem:** what went wrong, with evidence (log file, session, user correction, audit flag).
- **Change:** the exact edit (quote the old and new text, or link the commit).
- **Predicts:** what should be different in the next sessions, and how you will check it.
- **Models:** which agents and models it was written for (for example claude-opus-5-5, gpt-6.3).
- **Outcome:** pending

-->

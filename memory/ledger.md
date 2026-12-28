# Instruction ledger

Last review: never

Each change to `AGENTS.md`, `CLAUDE.md`, a skill, or the memory protocol, with the problem it addressed and whether it worked.
Write the prediction **before** you see the result, and fill in the outcome after a few sessions. Keep rejected attempts, so nobody tries them again.

Outcomes: `pending` · `kept` (it fixed what it predicted) · `narrowed` (kept, with a condition) · `rejected` (made things worse or did nothing; say what) · `not evaluated` (never got a fair test; say why).

## L-004 · 2026-12-20 · channel folders in the project map and skills
- **Problem:** The project map described ID-only folders and the search skill assumed that a video folder was one level below the library root.
- **Change:** Document the channel layout in `AGENTS.md` and in both skills. Read the actual folder from the CLI and search transcript files at either depth.
- **Predicts:** Agents will open the correct path for both layouts, including folders with spaces, without guessing from the ID.
- **Models:** Codex.
- **Outcome:** pending (2026-12-27). The channel-folder half holds in the 2 extractions since 3b83b7a (Codex on gpt-6.1-terra, Claude Code on claude-opus-5-5): both took the folder from the command output and opened it the first time, with spaces, `&` and `#` in the name; Codex used an ID wildcard inside the printed channel folder instead of the full path. The ID-only layout and the `youtube-find` search are untested: no ID-only folder is left after the migration, and no session has run `find` since. One `youtube-find` session closes the search half; the ID-only half rests on `test_index_migrates_legacy_extract_without_refetching` alone.

## L-003 · 2026-12-15 · rules name their enforcer; corrections become checks first
- **Problem:** rules were prose, with nothing saying which were checked. Two already were: rule 3 by the `offline` fixture from the first day of code, and rule 2 by a CLI test. A correction saved only as a `feedback` topic stays unchecked, with no scope.
- **Change:**
  - each rule in `AGENTS.md` ends with what enforces it; rule 1 names the missing part (a secret scanner);
  - the corrections line now asks for a check first;
  - `memory/README.md` gains "Corrections: checks before prose" and an "Applies when" line;
  - `check_memory.py` reports unscoped `feedback` topics.
  - From project-initializer L-007.
- **Predicts:** (1) the next recurring correction gets a proposed check, or a reason why not; (2) new rules carry `Enforced by` or `Not enforced`; (3) no test reaches the network (the fixture fails it). Check with learning-loop after about 20 sessions.
- **Models:** claude-opus-5-5.
- **Outcome:** pending (2026-12-27). Only part 3 could be checked, and it holds: the `offline` fixture is unchanged, the two tests added in 3b83b7a stub YouTube, and 34 tests passed in a Codex session on 2026-12-20. Parts 1 and 2 are untested, because no session has corrected an agent and no rule has been added in 3 working sessions, far short of the 20 asked for. The first recurring correction and the first new rule close it; Codex (gpt-6.1-terra, gpt-6.2-sol) now works here beside claude-opus-5-5.

## L-002 · 2026-12-14 · AGENTS.md > Map and Commands; skills youtube-extract and youtube-find
- **Problem:** the first code landed, so Map and Commands were placeholders. The owner asked for skills that any coding agent can use.
- **Change:** filled in Map and Commands (no rule changed), and added the two skills.
- **Predicts:** (1) given a YouTube link, an agent runs fetch, frames and finish without reading the source; (2) it opens the sheets and replaces bad frames instead of keeping the exact transcript time; (3) asked about an earlier video, it runs `find` before fetching again. Check in the next few extractions, at least one of them with Codex or Antigravity.
- **Models:** written by Claude for Claude Code, Codex and Antigravity. Tested so far only by the author, on one video.
- **Outcome:** pending (2026-12-27). Parts 1 and 2 are confirmed on 3 extractions (2 with Codex on gpt-6.1-terra, 1 with Claude Code on claude-opus-5-5): each ran fetch, frames and finish without reading the source, opened every sheet, and kept the exact transcript time for only 2 of 37 frames. Part 3 is untested, because no session has asked about an earlier video. One session that answers such a question with `find` before any `fetch` closes it; no extraction has used Antigravity yet.

## L-001 · 2026-12-14 · initial agent setup
- **Problem:** a new, empty, public repo. Nothing yet told agents what it is for, what is known about fetching transcripts, or what must never be committed.
- **Change:** project-init scaffold: `AGENTS.md` (the purpose; rules for a public repo, transcript timestamps and no live calls in tests), `CLAUDE.md`/`GEMINI.md` imports, `MEMORY.md` with the `fetching-transcripts` topic seeded from knowledge-graph-system, `docs/decisions.md` (D-001, D-002, Q-1, Q-2), and `.gitignore` lines for `memory/MEMORY_*.md` and `.env`.
- **Predicts:** (1) agents read `MEMORY.md` at start, and read `fetching-transcripts` before writing fetch code; (2) the first fetch code uses `.fetch()` on an instance and keeps segment times; (3) no secret, `.env` or `memory/MEMORY_*.md` file is ever committed; (4) tests run offline; (5) Map and Commands get filled as code lands. Check with the `learning-loop` skill, if it is installed on your machine, or by reading the first PRs.
- **Models:** claude-opus-5-5 wrote it; written for Claude Code, Codex and Antigravity.
- **Outcome:** kept (2026-12-27). All five parts hold across 3 working sessions (Claude Code and Codex) plus one Antigravity record, PRs #1 to #3 and commit 3b83b7a: `MEMORY.md` and the transcripts topic were read before fetch code was written, e333ea4 uses the instance API (`list()` on an instance, then `fetch()` on the chosen track) and keeps segment times with a test, none of the 34 files ever pushed is a secret, `.env` or turn dump, tests run behind the `offline` fixture, and Map and Commands were filled in e333ea4. Three one-line sessions (connection checks and a greeting) skipped the startup read. Codex now runs here on gpt-6.1-terra and gpt-6.2-sol, which this entry was not written on.

<!-- Template for an entry; copy it above the line, newest first.

## L-001 · YYYY-MM-DD · AGENTS.md > Rules
- **Problem:** what went wrong, with evidence (log file, session, user correction, audit flag).
- **Change:** the exact edit (quote the old and new text, or link the commit).
- **Predicts:** what should be different in the next sessions, and how you will check it.
- **Models:** which agents and models it was written for (for example claude-opus-5-5, gpt-6.3).
- **Outcome:** pending

-->

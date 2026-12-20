# AGENTS.md

**youtube-extractor**: Extracts a YouTube video's transcript, its detailed metadata (title, description and more), and screenshots of the key moments, chosen from an understanding of the video.

This codebase is yours to build on. The rules below record what has been decided so far. If one looks wrong, say so and propose a change; don't work around it.

## Start of session

1. Read `MEMORY.md`. It is a short index of what earlier sessions learned. Open a topic file only when its line is relevant to the task.
2. If the task touches an open question, check "Open" in `docs/decisions.md`.

Don't bulk-read `memory/log/`. Logs are raw notes waiting to be distilled.

## Map

- `src/youtube_extractor/`: the `youtube-extractor` command. `cli.py` (the commands), `youtube.py` (every call to YouTube), `frames.py` (ffmpeg), `store.py` (folders, `INDEX.md`, search).
- `.agents/skills/`: `youtube-extract` (the workflow an agent follows) and `youtube-find` (look up earlier videos). If you change a command's options or output, update the skills and `README.md` too.
- `tests/`: offline; `conftest.py` blocks network connections.
- `videos/`: extracted videos under `<channel>/<date>_<title>_<video-id>/`, plus the generated `INDEX.md`. Gitignored (D-006).
- Stack: Python. `youtube-transcript-api` for transcripts, `yt-dlp` for metadata and for the video that screenshots are cut from (D-002).
- `docs/decisions.md`: decisions made, and questions still open.

## Commands

- Setup: `uv sync` (needs Python 3.11+; uv finds or installs one. Don't use the system `python3`)
- Run: `uv run youtube-extractor --help`
- Test: `uv run pytest`; a single test: `uv run pytest tests/test_cli.py -k finish`

## Rules

1. **This repo is public.** Never commit credentials (proxy logins, cookie files, API keys, `.env`), and keep personal details out of code, docs and `memory/`. Why: everything pushed to GitHub is world-readable. `memory/MEMORY_*.md` is gitignored because a machine-level Codex hook writes turn dumps there (D-001). Enforced in part by `.gitignore` (`.env`, `memory/MEMORY_*.md`). Credentials pasted into code or docs aren't checked; a secret scanner in a pre-commit hook would be the candidate check.
2. **Transcript timestamps survive from fetch to output.** Keep each segment's start and duration; never join the text into one string and drop them. Why: screenshots are taken at the times of key moments, so the transcript is the clock. Before you write transcript-fetching code, read `memory/topics/fetching-transcripts.md`. Enforced by: `tests/test_cli.py::test_fetch_saves_the_video_once_and_keeps_segment_times`.
3. **Tests don't call YouTube or a model.** Use saved fixtures, and make live calls only when the user asks. Why: YouTube blocks IPs that send many requests, and model calls cost money. Enforced by: the autouse `offline` fixture in `tests/conftest.py`, which fails any test that opens a network connection. Live calls outside tests are not enforced; ask first.

## Done means

- The change does what was asked, and nothing the user didn't ask for.
- You ran the smallest check that proves it, and you report what you ran, what you didn't run, and why.
- You don't claim it works somewhere you didn't test. Passing locally doesn't prove it works in production.
- Docs and memory are updated when behavior or a convention changed.

## Memory

Repo memory is shared by every agent and person working here. It holds what the next session needs and can't get from the code or git history. Details: `memory/README.md`.

- **During work**, append notes to `memory/log/YYYY-MM-DD-<slug>.md`: one file per session, at most about 30 lines. Never overwrite another session's log.
- **Durable lessons** (a convention, a gotcha, a decision, a correction from the user) go in `memory/topics/<slug>.md`, with one line added to `MEMORY.md`. If a topic is wrong or stale, edit or delete it. Don't append a "supersedes" note.
- **Not memory:** progress status, PR numbers, deploy SHAs (git and PRs hold those), secrets, and personal details about people.
- If the user corrects you in a way that will apply again, first propose a check that makes the mistake impossible (structure, a type, a lint rule whose message names the fix, or a test; see "Corrections" in `memory/README.md`). Save a `feedback` topic, with its reason and when it applies, only for what needs judgment.
- If `MEMORY.md` is over 150 lines, distill before adding more (see `memory/README.md`).

## Skills

Project skills live in `.agents/skills/<name>/SKILL.md`. Codex and Antigravity read that folder directly. `.claude/skills/<name>` holds symlinks to it for Claude Code. After you add or rename a skill, run `.agents/sync-skills.sh`. Always edit the copy in `.agents/`.

## Changing these instructions

- Propose edits to this file, `CLAUDE.md` or a skill to the user. Don't make them silently.
- Record each accepted change in `memory/ledger.md`: what went wrong, what changed, and what it should fix. Later sessions record whether it worked.
- Narrow a rule ("only when ...") instead of deleting one that helped. Delete rules the agent follows without being told.

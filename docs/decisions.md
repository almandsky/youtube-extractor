# Decisions

Questions that need the owner's choice, and the decisions made. Agents add a question here instead of burying it in a log.
A decision can replace an earlier one; the earlier one stays, marked as replaced.

## Open

| # | Question | Options | Recommended default | Raised |
|---|---|---|---|---|

## Decided

### D-006 · Organize the library by channel and upload date · 2026-12-20
Status: accepted (replaces D-003's folder layout)
Reason: the owner chose `videos/<channel>/<date>_<title>_<video-id>/` so the library can be browsed by channel. Keep the ID for command lookup, even when a title changes. The library remains gitignored and the index is generated. Use `index --migrate` to move earlier extracts using their saved metadata.

### D-005 · uv is the only prerequisite; ffmpeg and Deno come as Python packages · 2026-12-14
Status: accepted
Reason: the owner left the language open ("easier / simpler"). Python stays (D-002), because both YouTube libraries are Python. `imageio-ffmpeg` and `yt-dlp[deno]` bundle the binaries, so nobody needs `sudo` or a separate runtime. It costs about 40 MB of download for Deno. Installing for use outside this repo is an optional editable `uv tool install`, so there is still one `videos/` library.
Alternatives considered: Node.js, which would still have to run `yt-dlp`; asking people to install `ffmpeg` and a JavaScript runtime.

### D-004 · The coding agent that runs the skill chooses the key moments and reviews the frames · 2026-12-14
Status: accepted (answers Q-2)
Reason: the owner's choice. The agent reads the timestamped transcript and picks times, looks at a few frames near each one, and adjusts. No API key, and no model calls in the code. The video is downloaded whole, frames are cut with ffmpeg, and the video is then deleted.
Alternatives considered: scene-change detection first; a vision model over sampled frames; seeking in the remote stream without downloading.

### D-003 · Output goes to a gitignored `videos/<video id>/`, with a generated `INDEX.md` · 2026-12-14
Status: accepted (answers Q-1), folder layout replaced by D-006
Reason: the owner's choice. The repo is public, and the content belongs to others. The index is rebuilt from the folders, so it can't drift from them.
Alternatives considered: committing sample output.

### D-002 · Python, with yt-dlp, and transcripts the way knowledge-graph-system fetches them · 2026-12-14
Status: accepted
Reason: the owner chose Python and yt-dlp, and pointed to knowledge-graph-system's transcript fetching (`youtube-transcript-api`) because it is known to work locally. See `memory/topics/fetching-transcripts.md`.
Alternatives considered: Node/TypeScript.

### D-001 · Commit memory to this public repo, but keep the Codex hook's turn dumps out · 2026-12-14
Status: accepted
Reason: shared memory works only if it is committed. The repo is public, so memory holds no personal details or secrets (AGENTS.md rule 1). A machine-level Codex `notify` hook writes `memory/MEMORY_YYYYMMDD.md` turn dumps into any repo with `memory/`. `.gitignore` excludes them, and `.agents/check_memory.py` still reports them.
Alternatives considered: keep all memory local (gitignored); make the repo private.

<!-- Template, newest first:

### D-001 · <decision in one line> · YYYY-MM-DD
Status: accepted | replaced by D-00X
Reason: why this option, and what it costs.
Alternatives considered: ...
-->

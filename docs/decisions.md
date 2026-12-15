# Decisions

Questions that need the owner's choice, and the decisions made. Agents add a question here instead of burying it in a log.
A decision can replace an earlier one; the earlier one stays, marked as replaced.

## Open

| # | Question | Options | Recommended default | Raised |
|---|---|---|---|---|
| Q-1 | Where do downloaded videos, frames and other output go, and are any committed? | (a) a gitignored output folder; (b) commit sample output | (a). The repo is public, and videos and frames are third-party content. Commit only small test fixtures you're allowed to share. | 2026-12-14 |
| Q-2 | How are key moments chosen? | (a) a model reads the timestamped transcript (plus the video's chapters, if it has any) and picks times, then frames are cut at those times; (b) scene-change detection first, then a model ranks the scenes; (c) a vision model looks at sampled frames | (a), because it is cheapest and the transcript already carries the meaning. Snapping to a nearby scene change can come later. Which model, and any cost limit per video, are decided with it. | 2026-12-14 |

## Decided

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

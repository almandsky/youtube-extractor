---
name: fetching-transcripts
description: How to fetch a YouTube transcript with timestamps (the method that works locally in knowledge-graph-system), its errors, and the library's traps
type: reference
status: active
updated: 2026-12-14
evidence: user, 2026-12-14 (works locally); knowledge-graph-system src/main.py and src/services/document_intake.py; youtube-transcript-api 1.1.0 and 1.2.6 source; live run on O_zcc6Xl12g, 2026-12-14
---

The owner's knowledge-graph-system repo fetches transcripts with `youtube-transcript-api` (pinned at 1.1.0), directly from this machine, with no proxy. The owner reports that it works locally.

- **Use the instance API:** `YouTubeTranscriptApi().fetch(video_id, languages=["en"])` returns a `FetchedTranscript` whose snippets carry `text`, `start` and `duration` (`.to_raw_data()` gives a list of dicts). `YouTubeTranscriptApi.get_transcript(...)`, which knowledge-graph-system still calls, is deprecated in 1.x. It is a classmethod that builds its own client, so calling it on an instance created with `proxy_config=` silently skips the proxy.
- **Language:** the default is `("en",)`, so a video without English captions raises `NoTranscriptFound`. Pass a priority list, or use `.list(video_id)` to see what exists (manual vs auto-generated).
- **AI dubs lie about the language:** a dubbed video lists auto-generated captions for every dub (21 languages for an English talk), and yt-dlp's `info["language"]` can be a dub's language ("ar" there). The original audio is the format with the highest `language_preference` (`spoken_language()` in `youtube.py`). So never take "the first" or "any" track before the spoken language.
- **Two kinds of failure:** `TranscriptsDisabled`, `NoTranscriptFound`, `VideoUnavailable`, `InvalidVideoId`, `AgeRestricted` and `VideoUnplayable` are about the video, so retrying won't help. Other `CouldNotRetrieveTranscript` errors mean YouTube refused the request (blocked IP, rate limit, page changed), so retry later. Servers and cloud IPs get blocked; knowledge-graph-system added an optional Webshare proxy (`WebshareProxyConfig`) for that.
- **Video ID:** knowledge-graph-system's `youtube_video_id()` accepts `watch?v=`, `youtu.be/`, `shorts/`, `embed/` and `live/` URLs and checks the 11-character ID. Reuse that behavior, not the two-regex version in its old `get_yt_transcript.py`.
- **Metadata:** knowledge-graph-system scrapes the watch page's HTML and uses `yt-dlp` only to list a playlist's or channel's URLs (`extract_flat`). `yt-dlp`'s info dict carries far more (title, description, chapters, duration, tags, upload date), and the same tool downloads the video that screenshots need. Frames also need `ffmpeg`. yt-dlp also needs a JavaScript runtime for YouTube: Deno is on by default, Node must be enabled (D-005).

**Why:** the owner asked that this repo start from the transcript method known to work locally, and screenshots must line up with transcript times (AGENTS.md rule 2).
**How to apply:** read this before writing fetch code. Keep the segments' times, sort errors into "about the video" and "retry later", and make the proxy optional.

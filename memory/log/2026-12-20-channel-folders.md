# 2026-12-20: Organize extracted videos by channel
agent: codex

- The owner chose `videos/<channel>/<date>_<title>_<video-id>/` to make saved videos easier to browse.
- Use the upload date in folder names and the video ID for command lookup. Move old extracts locally and preserve relative screenshot paths.
- `index --migrate` rebuilds the index after moving the folders. Legacy and new folders both work with ID lookup.
- Offline tests passed. Both saved extracts moved with byte-for-byte identical contents and working screenshot paths.

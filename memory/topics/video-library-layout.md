---
name: video-library-layout
description: Store videos by channel and upload date while keeping ID-based lookup.
type: decision
status: active
updated: 2026-12-20
evidence: user, 2026-12-20
---

Use `videos/<channel>/<date>_<title>_<video-id>/` for new extracts ([D-006](../../docs/decisions.md)). Commands use the ID to find the existing folder, which stays stable on refresh.

**Why:** The owner wants to browse videos by channel and keep each folder identifiable from its date, title, and ID.

**How to apply:** Use the path printed by `fetch` or `find`. Move ID-only folders with `index --migrate` using saved metadata. Keep screenshot paths relative to the video folder so a move preserves their links.

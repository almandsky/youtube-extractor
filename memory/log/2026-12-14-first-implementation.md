# 2026-12-14: first implementation
agent: claude

- Did: the `youtube-extractor` command, its offline tests, the `youtube-extract` and `youtube-find` skills, and the README install steps. Decisions D-003 to D-005.
- Did: one live extraction (O_zcc6Xl12g, a 17-minute talk): 84 MB downloaded, 12 screenshots, 2.8 MB kept.
- Learned: the frame at the exact transcript time is often a cross-fade between slides; 3 seconds later is usually clean. This is in the youtube-extract skill.
- Learned: AI dubs make the reported language and "any caption track" unreliable (now in the fetching-transcripts topic).
- Learned: ffmpeg 9 exits with an error when no frame is left, unless `-pix_fmt` is set (comment in `frames.py`).
- Open: not tried on a video without captions, a Short, a live stream or a multi-hour video, nor with Codex or Antigravity.
